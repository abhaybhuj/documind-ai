import base64
import io
import re
import threading
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx

from app.services.pdf_service import render_page_png
from app.services.vector_store import RetrievedChunk

_WORD_RE = re.compile(r"\w+", re.UNICODE)
_STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "in", "on", "at", "to", "for", "of", "with", "by", "from", "as",
    "what", "which", "who", "whom", "whose", "when", "where", "why", "how",
    "do", "does", "did", "can", "could", "will", "would", "should", "may",
    "and", "or", "but", "if", "then", "than", "that", "this", "these", "those",
    "about", "into", "it", "its", "their", "there", "they", "them", "you", "your",
}


@dataclass
class GenerationResult:
    answer: str
    abstained: bool
    model_used: str
    patram_mode: str


class PatramProvider(ABC):
    """Provider interface isolating BharatGen Patram 1.5 integration."""

    @abstractmethod
    def generate_grounded_answer(
        self,
        query: str,
        evidence: List[RetrievedChunk],
        document_paths: Dict[str, Path],
    ) -> GenerationResult:
        ...


def _estimate_tokens(text: str) -> int:
    return max(1, len(text) // 3)


def build_grounded_prompt(
    query: str,
    evidence: List[RetrievedChunk],
    max_prompt_tokens: int = 24000,
) -> str:
    """
    Assemble a grounded prompt within Patram 1.5's 32,768-token context limit
    (reserving headroom for vision tokens and max_new_tokens).
    """
    header = (
        "You are DocuMind AI powered by BharatGen Patram 1.5. "
        "Answer the user's question using ONLY the retrieved document evidence below. "
        "Cite supporting passages inline using [1], [2], etc. matching the source numbers. "
        "If the evidence does not contain enough information to answer the question, "
        "explicitly state: 'The answer was not found in the provided documents.' "
        "Never fabricate facts or citations.\n\n"
        "Retrieved Evidence:\n"
    )
    footer = f"\n\nQuestion: {query}\n\nGrounded Answer:"
    used_tokens = _estimate_tokens(header) + _estimate_tokens(footer)

    context_blocks = []
    for idx, chunk in enumerate(evidence, start=1):
        block = f"[{idx}] Document: {chunk.document_name} | Page {chunk.page_number}\n{chunk.content}"
        block_tokens = _estimate_tokens(block)
        if used_tokens + block_tokens > max_prompt_tokens:
            remaining_chars = max(0, (max_prompt_tokens - used_tokens) * 3)
            if remaining_chars > 120:
                context_blocks.append(block[:remaining_chars] + "...")
            break
        context_blocks.append(block)
        used_tokens += block_tokens

    context_text = "\n\n".join(context_blocks)
    return f"{header}{context_text}{footer}"


class DemoPatramAdapter(PatramProvider):
    def generate_grounded_answer(
        self,
        query: str,
        evidence: List[RetrievedChunk],
        document_paths: Dict[str, Path],
    ) -> GenerationResult:
        if not evidence:
            return GenerationResult(
                answer="The answer was not found in the provided documents.",
                abstained=True,
                model_used="Patram-1.5-Grounded-Demo",
                patram_mode="demo",
            )

        q_terms = {
            t for t in _WORD_RE.findall(query.lower())
            if len(t) > 1 and t not in _STOPWORDS
        }

        ranked_sentences: List[tuple[float, int, RetrievedChunk, str]] = []
        for cit_idx, chunk in enumerate(evidence, start=1):
            sentences = re.split(r"(?<=[.!?।])\s+|\n+", chunk.content.strip())
            for sent in sentences:
                clean = sent.strip()
                if len(clean) < 15:
                    continue
                s_terms = set(_WORD_RE.findall(clean.lower()))
                overlap = len(q_terms & s_terms) if q_terms else 0
                sent_score = overlap * 2.0 + chunk.score
                ranked_sentences.append((sent_score, cit_idx, chunk, clean))

        ranked_sentences.sort(key=lambda x: x[0], reverse=True)

        top_score = evidence[0].score
        best_overlap = 0
        if q_terms:
            combined_text = " ".join(c.content.lower() for c in evidence[:3])
            combined_terms = set(_WORD_RE.findall(combined_text))
            best_overlap = len(q_terms & combined_terms)

        if top_score < 0.12 or (q_terms and best_overlap == 0 and top_score < 0.55):
            return GenerationResult(
                answer="The answer was not found in the provided documents.",
                abstained=True,
                model_used="Patram-1.5-Grounded-Demo",
                patram_mode="demo",
            )

        selected = []
        seen_texts = set()
        for _, cit_idx, chunk, sent in ranked_sentences:
            norm = sent.lower()
            if norm in seen_texts:
                continue
            seen_texts.add(norm)
            selected.append((cit_idx, chunk, sent))
            if len(selected) >= 4:
                break

        if not selected:
            first = evidence[0]
            excerpt = first.content[:320].strip()
            answer = (
                f"Based on **{first.document_name}** (Page {first.page_number}), "
                f"{excerpt} [1]\n\n"
                "_Note: Running in Patram 1.5 Grounded Demo mode (extractive synthesis)._"
            )
        else:
            lead_cit, lead_chunk, lead_sent = selected[0]
            lines = [
                f"Based on the retrieved documents, here is the evidence-grounded answer:\n",
                f"- {lead_sent} [{lead_cit}]",
            ]
            for cit_idx, _, sent in selected[1:]:
                lines.append(f"- {sent} [{cit_idx}]")
            lines.append(
                "\n_Generated in Patram 1.5 Grounded Demo mode from verified page passages._"
            )
            answer = "\n".join(lines)

        return GenerationResult(
            answer=answer,
            abstained=False,
            model_used="Patram-1.5-Grounded-Demo",
            patram_mode="demo",
        )


class HuggingFacePatramAdapter(PatramProvider):
    def __init__(self, model_id: str, api_token: str, timeout: int = 60, max_tokens: int = 1024) -> None:
        self._model_id = model_id
        self._api_token = api_token
        self._timeout = timeout
        self._max_tokens = max_tokens
        self._fallback = DemoPatramAdapter()

    def generate_grounded_answer(
        self,
        query: str,
        evidence: List[RetrievedChunk],
        document_paths: Dict[str, Path],
    ) -> GenerationResult:
        if not evidence:
            return self._fallback.generate_grounded_answer(query, evidence, document_paths)

        if not self._api_token:
            res = self._fallback.generate_grounded_answer(query, evidence, document_paths)
            res.answer += "\n\n_(HF_API_TOKEN not configured; fell back to Grounded Demo mode.)_"
            return res

        prompt = build_grounded_prompt(query, evidence)
        top_chunk = evidence[0]
        pdf_path = document_paths.get(top_chunk.document_id)

        image_b64: Optional[str] = None
        if pdf_path and pdf_path.exists():
            try:
                png_bytes = render_page_png(pdf_path, top_chunk.page_number, dpi=120)
                image_b64 = base64.b64encode(png_bytes).decode("ascii")
            except Exception:
                image_b64 = None

        url = f"https://api-inference.huggingface.co/models/{self._model_id}"
        headers = {
            "Authorization": f"Bearer {self._api_token}",
            "Content-Type": "application/json",
        }
        payload: dict = {
            "inputs": {"prompt": prompt, **({"image": image_b64} if image_b64 else {})},
            "parameters": {"max_new_tokens": self._max_tokens, "do_sample": False},
        }

        try:
            with httpx.Client(timeout=self._timeout) as client:
                resp = client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()

            text = ""
            if isinstance(data, list) and data:
                text = data[0].get("generated_text", "")
            elif isinstance(data, dict):
                text = data.get("generated_text", "") or data.get("answer", "")

            text = text.strip()
            if not text:
                raise ValueError("Empty response from Hugging Face Inference API.")

            abstained = "not found in the provided documents" in text.lower()
            return GenerationResult(
                answer=text,
                abstained=abstained,
                model_used=self._model_id,
                patram_mode="hf_api",
            )
        except Exception as exc:
            res = self._fallback.generate_grounded_answer(query, evidence, document_paths)
            res.answer += f"\n\n_(Patram HF API unavailable: {exc}. Returned Grounded Demo synthesis.)_"
            return res


class VLLMPatramAdapter(PatramProvider):
    def __init__(
        self,
        model_id: str,
        base_url: str,
        api_key: str = "",
        timeout: int = 60,
        max_tokens: int = 1024,
    ) -> None:
        self._model_id = model_id
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._timeout = timeout
        self._max_tokens = max_tokens
        self._fallback = DemoPatramAdapter()

    def generate_grounded_answer(
        self,
        query: str,
        evidence: List[RetrievedChunk],
        document_paths: Dict[str, Path],
    ) -> GenerationResult:
        if not evidence:
            return self._fallback.generate_grounded_answer(query, evidence, document_paths)

        prompt = build_grounded_prompt(query, evidence)
        top_chunk = evidence[0]
        pdf_path = document_paths.get(top_chunk.document_id)

        content_parts: List[dict] = [{"type": "text", "text": prompt}]
        if pdf_path and pdf_path.exists():
            try:
                png_bytes = render_page_png(pdf_path, top_chunk.page_number, dpi=120)
                b64 = base64.b64encode(png_bytes).decode("ascii")
                content_parts.append(
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}}
                )
            except Exception:
                pass

        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"

        payload = {
            "model": self._model_id,
            "messages": [{"role": "user", "content": content_parts}],
            "max_tokens": self._max_tokens,
            "temperature": 0.0,
        }

        try:
            with httpx.Client(timeout=self._timeout) as client:
                resp = client.post(f"{self._base_url}/chat/completions", headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()

            text = data["choices"][0]["message"]["content"].strip()
            abstained = "not found in the provided documents" in text.lower()
            return GenerationResult(
                answer=text,
                abstained=abstained,
                model_used=self._model_id,
                patram_mode="vllm",
            )
        except Exception as exc:
            res = self._fallback.generate_grounded_answer(query, evidence, document_paths)
            res.answer += f"\n\n_(Patram vLLM endpoint unavailable: {exc}. Returned Grounded Demo synthesis.)_"
            return res


class LocalTransformersPatramAdapter(PatramProvider):
    def __init__(self, model_id: str, hf_token: str = "", max_tokens: int = 1024) -> None:
        self._model_id = model_id
        self._hf_token = hf_token or None
        self._max_tokens = max_tokens
        self._processor: Any = None
        self._model: Any = None
        self._device: str = "cpu"
        self._lock = threading.Lock()
        self._fallback = DemoPatramAdapter()

    def _ensure_loaded(self) -> None:
        if self._model is not None and self._processor is not None:
            return
        with self._lock:
            if self._model is not None and self._processor is not None:
                return
            import torch
            from transformers import AutoModelForImageTextToText, AutoProcessor

            self._device = "cuda:0" if torch.cuda.is_available() else "cpu"
            dtype = torch.bfloat16 if torch.cuda.is_available() else torch.float32
            self._processor = AutoProcessor.from_pretrained(
                self._model_id, trust_remote_code=True, token=self._hf_token
            )
            self._model = AutoModelForImageTextToText.from_pretrained(
                self._model_id,
                trust_remote_code=True,
                torch_dtype=dtype,
                device_map=self._device,
                token=self._hf_token,
            ).eval()

    def generate_grounded_answer(
        self,
        query: str,
        evidence: List[RetrievedChunk],
        document_paths: Dict[str, Path],
    ) -> GenerationResult:
        if not evidence:
            return self._fallback.generate_grounded_answer(query, evidence, document_paths)

        try:
            import torch
            from PIL import Image

            self._ensure_loaded()
            prompt = build_grounded_prompt(query, evidence)
            top_chunk = evidence[0]
            pdf_path = document_paths.get(top_chunk.document_id)

            image = None
            if pdf_path and pdf_path.exists():
                png_bytes = render_page_png(pdf_path, top_chunk.page_number, dpi=120)
                image = Image.open(io.BytesIO(png_bytes)).convert("RGB")

            if image is not None:
                messages = [
                    {
                        "role": "user",
                        "content": [
                            {"type": "image", "image": image},
                            {"type": "text", "text": prompt},
                        ],
                    }
                ]
                inputs = self._processor.apply_chat_template(
                    messages,
                    add_generation_prompt=True,
                    tokenize=True,
                    return_dict=True,
                    return_tensors="pt",
                ).to(self._model.device)
            else:
                inputs = self._processor(text=prompt, return_tensors="pt").to(self._model.device)

            with torch.no_grad():
                output_ids = self._model.generate(
                    **inputs, max_new_tokens=self._max_tokens, do_sample=False
                )

            input_len = inputs["input_ids"].shape[1]
            text = self._processor.batch_decode(
                output_ids[:, input_len:], skip_special_tokens=True
            )[0].strip()
            if not text:
                raise ValueError("Empty generation from local Patram 1.5 model.")

            abstained = "not found in the provided documents" in text.lower()
            return GenerationResult(
                answer=text,
                abstained=abstained,
                model_used=self._model_id,
                patram_mode="local_transformers",
            )
        except Exception as exc:
            res = self._fallback.generate_grounded_answer(query, evidence, document_paths)
            res.answer += f"\n\n_(Patram local_transformers unavailable: {exc}. Returned Grounded Demo synthesis.)_"
            return res


def build_patram_provider(
    mode: str,
    model_id: str,
    hf_token: str = "",
    vllm_base_url: str = "",
    vllm_api_key: str = "",
    timeout: int = 60,
    max_tokens: int = 1024,
) -> PatramProvider:
    normalized = (mode or "demo").lower().strip()
    if normalized == "local_transformers":
        return LocalTransformersPatramAdapter(
            model_id=model_id,
            hf_token=hf_token,
            max_tokens=max_tokens,
        )
    if normalized == "hf_api":
        return HuggingFacePatramAdapter(
            model_id=model_id,
            api_token=hf_token,
            timeout=timeout,
            max_tokens=max_tokens,
        )
    if normalized == "vllm":
        return VLLMPatramAdapter(
            model_id=model_id,
            base_url=vllm_base_url,
            api_key=vllm_api_key,
            timeout=timeout,
            max_tokens=max_tokens,
        )
    return DemoPatramAdapter()

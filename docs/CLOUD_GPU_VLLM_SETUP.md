# Running BharatGen Patram 1.5 on a Cloud GPU (Colab / RunPod / Lightning AI)

Use this guide to host **`bharatgenai/Patram1.5-7B`** on a **20 GB+ VRAM Cloud GPU** (A10G, L4, A100, or RTX 4090) and connect it to your local **DocuMind AI** app.

---

## Step 1: Start vLLM on the Cloud GPU

Run these commands in your Cloud GPU terminal or Colab/Jupyter cell:

```bash
pip install -q vllm huggingface_hub
```

Set your Hugging Face token (do not commit it):
```bash
export HF_TOKEN="hf_your_token_here"
```

Start the OpenAI-compatible vLLM server on port `30000`:
```bash
nohup python -m vllm.entrypoints.openai.api_server \
  --model bharatgenai/Patram1.5-7B \
  --trust-remote-code \
  --dtype bfloat16 \
  --max-model-len 32768 \
  --host 0.0.0.0 \
  --port 30000 > vllm.log 2>&1 &
```

Wait ~1–3 minutes for the weights to download and load, then verify it is ready:
```bash
curl http://127.0.0.1:30000/v1/models
```

---

## Step 2: Expose Port 30000 to Your Local PC

If you are on **RunPod**, you can use the Pod's HTTP Proxy URL for port `30000` directly.

If you are on **Google Colab / Lightning AI / Kaggle**, create a free instant HTTPS tunnel using `cloudflared`:
```bash
wget -q https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 -O cloudflared
chmod +x cloudflared
./cloudflared tunnel --url http://127.0.0.1:30000
```
Copy the `https://....trycloudflare.com` URL printed in the output.

---

## Step 3: Connect Local DocuMind AI

Edit `d:\documind-ai\.env` on your Windows PC:

```env
PATRAM_MODE=vllm
PATRAM_MODEL_ID=bharatgenai/Patram1.5-7B
PATRAM_VLLM_BASE_URL=https://your-tunnel-url.trycloudflare.com/v1
```

Restart your local backend:
```powershell
cd d:\documind-ai\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

Now open `http://localhost:5173` — every question in **AI Workspace** will retrieve the top PDF passages locally and send the **rendered PDF page image + grounded prompt** to **BharatGen Patram 1.5** on your Cloud GPU!

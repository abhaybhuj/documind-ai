from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.core.config import Settings, get_settings
from app.core.database import init_db
from app.services.embeddings import build_embedding_provider
from app.services.patram_adapter import build_patram_provider
from app.services.rag_service import RAGService
from app.services.vector_store import HybridVectorStore


def create_app(custom_settings: Settings | None = None) -> FastAPI:
    settings = custom_settings or get_settings()
    settings.ensure_directories()
    init_db(settings.SQLITE_DB_PATH)

    embedder = build_embedding_provider(
        provider_name=settings.EMBEDDING_PROVIDER,
        dim=settings.EMBEDDING_DIM,
        base_url=settings.OPENAI_EMBEDDING_BASE_URL,
        api_key=settings.OPENAI_EMBEDDING_API_KEY,
        model=settings.EMBEDDING_MODEL,
    )
    vector_store = HybridVectorStore(index_dir=settings.INDEX_DIR, embedding_provider=embedder)
    patram = build_patram_provider(
        mode=settings.PATRAM_MODE,
        model_id=settings.PATRAM_MODEL_ID,
        hf_token=settings.resolved_hf_token,
        vllm_base_url=settings.PATRAM_VLLM_BASE_URL,
        vllm_api_key=settings.PATRAM_VLLM_API_KEY,
        timeout=settings.PATRAM_TIMEOUT_SECONDS,
        max_tokens=settings.PATRAM_MAX_TOKENS,
    )
    rag_service = RAGService(settings=settings, vector_store=vector_store, patram=patram)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.settings = settings
        app.state.rag_service = rag_service
        yield

    app = FastAPI(
        title=settings.APP_NAME,
        description="Evidence-grounded document understanding and retrieval powered by BharatGen Patram 1.5",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.rag_service = rag_service

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(router)
    return app


app = create_app()


import logging

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from src.aub_rag.api.schemas import (
    HealthResponse,
    RAGQueryRequest,
    RAGQueryResponse,
)

from src.aub_rag.generation.pipeline import RAGPipeline


logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize and clean up application resources."""

    logger.info("Initializing RAG pipeline...")

    rag_pipeline = RAGPipeline()
    app.state.rag_pipeline = rag_pipeline

    logger.info("RAG pipeline initialized successfully.")

    yield

    logger.info("Closing RAG pipeline...")
    rag_pipeline.close()

    logger.info("RAG pipeline closed.")


app = FastAPI(
    title="InsurTech Platform API",
    description="REST API for the GDV AUB 2020 RAG assistant.",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["Health"],
)
def health_check():
    """Check whether the API is running."""

    return HealthResponse(
        status="ok",
        rag_pipeline="initialized",
    )


@app.post(
    "/api/v1/rag/query",
    response_model=RAGQueryResponse,
    tags=["RAG"],
)
def query_rag(
    request: RAGQueryRequest,
    http_request: Request,
):
    """Retrieve relevant document chunks and generate an answer."""

    rag_pipeline: RAGPipeline = http_request.app.state.rag_pipeline

    try:
        result = rag_pipeline.answer(
            question=request.question,
            response_language=request.response_language,
            top_k=request.top_k,
            score_threshold=request.score_threshold,
        )

        return RAGQueryResponse(**result)

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        logger.exception("RAG query failed.")

        raise HTTPException(
            status_code=500,
            detail="An internal error occurred while processing the RAG query.",
        ) from exc

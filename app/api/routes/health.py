from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/api/health")
async def health():
    return {
        "status": "ok",
        "llm": "farsi-llama2-q4_k_m-imat.gguf",
        "rag": True,
    }


from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.chat import KnowledgeIngest
from app.services.rag_service import RAGService

router = APIRouter(prefix="/api/rag", tags=["rag"])


@router.post("/ingest")
async def ingest_knowledge(
    data: KnowledgeIngest,
    db: Session = Depends(get_db),
):
    """
    اینجست محتوای دانش پایه به RAG.
    """
    try:
        record_id = RAGService.add_knowledge_base(
            content=data.content, source=data.source, tags=data.tags
        )
        return {
            "status": "success",
            "message": "محتوای دانش پایه با موفقیت افزوده شد",
            "id": record_id,
        }
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"خطا در افزودن محتوا: {str(e)}")


@router.get("/stats")
async def get_rag_stats(db: Session = Depends(get_db)):
    """
    دریافت آمار RAG شامل تعداد کل documents و breakdown بر اساس type.
    """
    try:
        stats = RAGService.get_stats()
        return {"status": "success", "stats": stats}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"خطا در دریافت آمار: {str(e)}")


@router.delete("/clear")
async def clear_rag(
    clear_type: str = Query("all", description="نوع پاک‌سازی: all, knowledge_base, conversations"),
    db: Session = Depends(get_db),
):
    """
    پاک کردن RAG بر اساس type.
    - all: پاک کردن همه
    - knowledge_base: فقط knowledge base
    - conversations: فقط conversations
    """
    try:
        if clear_type not in ["all", "knowledge_base", "conversations"]:
            raise HTTPException(
                status_code=400,
                detail="نوع پاک‌سازی باید یکی از این موارد باشد: all, knowledge_base, conversations",
            )

        deleted = RAGService.clear(clear_type)
        msg = "هیچ محتوایی برای پاک کردن وجود ندارد" if deleted == 0 else f"{deleted} مورد با موفقیت پاک شد"
        return {"status": "success", "message": msg, "deleted_count": deleted}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"خطا در پاک کردن: {str(e)}")


@router.get("/search")
async def search_rag(
    query: str = Query(..., description="متن جستجو"),
    top_k: int = Query(5, ge=1, le=20, description="تعداد نتایج"),
    db: Session = Depends(get_db),
):
    """
    جستجو در RAG (هم knowledge base و هم conversations).
    """
    try:
        if not query or not query.strip():
            raise HTTPException(status_code=400, detail="کوئری خالی قابل قبول نیست")

        if top_k < 1 or top_k > 20:
            raise HTTPException(
                status_code=400, detail="top_k باید بین 1 تا 20 باشد"
            )

        documents = RAGService.search_all(query=query, top_k=top_k)
        return {"status": "success", "query": query, "results": documents, "count": len(documents)}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"خطا در جستجو: {str(e)}")

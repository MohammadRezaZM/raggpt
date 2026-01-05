from pathlib import Path
from typing import Optional, Dict, Any
import os
import json

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Header
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.services.rag_service import RAGService
from app.core.config import settings

router = APIRouter(prefix="/api/admin", tags=["admin"])

# رمز عبور ادمین
ADMIN_PASSWORD = "Samiz123!@#"

# مسیر ذخیره فایل‌ها
DOCS_DIR = Path("./docs-content")
DOCS_DIR.mkdir(exist_ok=True)

# پسوندهای مجاز
ALLOWED_EXTENSIONS = {".txt", ".md", ".mdx"}

# مسیر فایل تنظیمات LLM
LLM_SETTINGS_FILE = Path("./llm_settings.json")


def get_llm_settings() -> Dict[str, Any]:
    """دریافت تنظیمات LLM از فایل یا مقادیر پیش‌فرض"""
    if LLM_SETTINGS_FILE.exists():
        try:
            with open(LLM_SETTINGS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading LLM settings: {e}")

    # مقادیر پیش‌فرض
    return {
        "max_tokens": settings.LLM_MAX_TOKENS,
        "temperature": settings.LLM_TEMPERATURE,
        "top_p": settings.LLM_TOP_P,
        "repeat_penalty": settings.LLM_REPEAT_PENALTY,
        "n_ctx": settings.LLM_N_CTX,
        "n_threads": settings.LLM_N_THREADS,
        "n_batch": settings.LLM_N_BATCH
    }


def save_llm_settings(settings_dict: Dict[str, Any]) -> bool:
    """ذخیره تنظیمات LLM در فایل"""
    try:
        with open(LLM_SETTINGS_FILE, 'w', encoding='utf-8') as f:
            json.dump(settings_dict, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"Error saving LLM settings: {e}")
        return False


@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    password: Optional[str] = Header(None, alias="X-Admin-Password"),
    db: Session = Depends(get_db),
):
    """
    بارگذاری فایل و افزودن آن به پایگاه دانش
    """
    # بررسی رمز عبور
    if not password or password != ADMIN_PASSWORD:
        raise HTTPException(
            status_code=401,
            detail="رمز عبور اشتباه است"
        )

    # بررسی پسوند فایل
    file_ext = Path(file.filename).suffix.lower()
    if file_ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"پسوند فایل مجاز نیست. پسوندهای مجاز: {', '.join(ALLOWED_EXTENSIONS)}"
        )

    try:
        # خواندن محتوای فایل
        content = await file.read()
        content_text = content.decode('utf-8')

        # ذخیره فایل در پوشه docs-content
        file_path = DOCS_DIR / file.filename
        with open(file_path, 'wb') as f:
            f.write(content)

        # افزودن به پایگاه دانش
        source_name = file.filename
        record_id = RAGService.add_knowledge_base(
            content=content_text,
            source=source_name,
            tags=["uploaded_file"]
        )

        # بازسازی ایندکس برای اطمینان از به‌روز بودن
        RAGService.initialize_index()

        return {
            "status": "success",
            "message": f"فایل '{file.filename}' با موفقیت بارگذاری و به پایگاه دانش افزوده شد",
            "file_name": file.filename,
            "record_id": record_id,
            "file_size": len(content),
        }

    except UnicodeDecodeError:
        raise HTTPException(
            status_code=400,
            detail="خطا در خواندن فایل. لطفاً مطمئن شوید فایل به صورت UTF-8 ذخیره شده است"
        )
    except Exception as e:
        # در صورت خطا، فایل ذخیره شده را پاک کن
        file_path = DOCS_DIR / file.filename
        if file_path.exists():
            try:
                file_path.unlink()
            except:
                pass
        
        raise HTTPException(
            status_code=500,
            detail=f"خطا در پردازش فایل: {str(e)}"
        )


@router.get("/llm-settings")
async def get_llm_settings_endpoint(
    password: Optional[str] = Header(None, alias="X-Admin-Password")
):
    """
    دریافت تنظیمات فعلی LLM
    """
    # بررسی رمز عبور
    if not password or password != ADMIN_PASSWORD:
        raise HTTPException(
            status_code=401,
            detail="رمز عبور اشتباه است"
        )

    return {
        "status": "success",
        "settings": get_llm_settings()
    }


@router.post("/llm-settings")
async def update_llm_settings(
    new_settings: Dict[str, Any],
    password: Optional[str] = Header(None, alias="X-Admin-Password")
):
    """
    بروزرسانی تنظیمات LLM
    """
    # بررسی رمز عبور
    if not password or password != ADMIN_PASSWORD:
        raise HTTPException(
            status_code=401,
            detail="رمز عبور اشتباه است"
        )

    # اعتبار سنجی تنظیمات
    required_fields = ["max_tokens", "temperature", "top_p", "repeat_penalty", "n_ctx", "n_threads", "n_batch"]
    for field in required_fields:
        if field not in new_settings:
            raise HTTPException(
                status_code=400,
                detail=f"فیلد {field} الزامی است"
            )

    # بررسی محدوده مقادیر
    if not (1 <= new_settings["max_tokens"] <= 1000):
        raise HTTPException(status_code=400, detail="max_tokens باید بین 1 تا 1000 باشد")

    if not (0.0 <= new_settings["temperature"] <= 2.0):
        raise HTTPException(status_code=400, detail="temperature باید بین 0.0 تا 2.0 باشد")

    if not (0.0 <= new_settings["top_p"] <= 1.0):
        raise HTTPException(status_code=400, detail="top_p باید بین 0.0 تا 1.0 باشد")

    if not (0.0 <= new_settings["repeat_penalty"] <= 2.0):
        raise HTTPException(status_code=400, detail="repeat_penalty باید بین 0.0 تا 2.0 باشد")

    if not (512 <= new_settings["n_ctx"] <= 32768):
        raise HTTPException(status_code=400, detail="n_ctx باید بین 512 تا 32768 باشد")

    if not (1 <= new_settings["n_threads"] <= 16):
        raise HTTPException(status_code=400, detail="n_threads باید بین 1 تا 16 باشد")

    if not (1 <= new_settings["n_batch"] <= 512):
        raise HTTPException(status_code=400, detail="n_batch باید بین 1 تا 512 باشد")

    # ذخیره تنظیمات
    if save_llm_settings(new_settings):
        return {
            "status": "success",
            "message": "تنظیمات LLM با موفقیت بروزرسانی شد"
        }
    else:
        raise HTTPException(
            status_code=500,
            detail="خطا در ذخیره تنظیمات"
        )


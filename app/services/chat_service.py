import time
from sqlalchemy.orm import Session
from typing import Callable, Optional

from app.repositories import ConversationRepository, UserRepository
from app.services.llm_service import LLMService
from app.services.rag_service import RAGService
from app.services.chatgpt_service import ChatGPTService


class ChatService:
    """
    Encapsulates conversation logic: user validation, LLM prompting, persistence, and RAG.
    """

    RAG_TEST_MODE = False

    @staticmethod
    def validate_national_id(national_id: str) -> bool:
        if len(national_id) != 10 or not national_id.isdigit():
            return False
        check = int(national_id[9])
        s = sum(int(national_id[i]) * (10 - i) for i in range(9)) % 11
        return (s < 2 and check == s) or (s >= 2 and check == 11 - s)

    @classmethod
    def ensure_user(cls, db: Session, national_id: str):
        user = UserRepository.get_by_national_id(db, national_id)
        if not user:
            user = UserRepository.create(db, national_id)
        return user

    @classmethod
    def build_prompt(cls, message: str, rag_context: str) -> str:
        return f"""\
<|system|>
شما یک دستیار فارسی دقیق هستید.
فقط به زبان فارسی پاسخ بده.
پاسخ باید کوتاه، مرتبط و دقیق باشد.
اگر جواب را نمی‌دانید، بگویید «نمی‌دانم».

اطلاعات زیر را فقط در صورت مرتبط بودن استفاده کن:
{rag_context or "—"}

<|user|>
{message}

<|assistant|>
"""

    @classmethod
    def handle_chat(
        cls,
        db: Session,
        national_id: str,
        message: str,
        enable_chatgpt: bool = False,
        progress_callback: Optional[Callable[[str, float, Optional[str]], None]] = None,
    ) -> tuple[str, dict]:
        """
        Handle chat request with optional progress callback.
        progress_callback: function(step_name: str, duration: float, details: Optional[str])
        Returns: (response_text, timing_info)
        """
        user = UserRepository.get_by_national_id(db, national_id)
        if not user:
            raise ValueError("user_not_found")

        # Dictionary to store timing information
        timing_info = {}

        # Step 1: دریافت سوال از کاربر
        if progress_callback:
            progress_callback("دریافت سوال از کاربر", 0.0, message)
        
        # Step 2: تبدیل سوال به وکتور و جستجوی مشابهت (گفتگو + دانش پایه)
        step_start = time.time()
        conv_context, conv_time = RAGService.search_similar(message, national_id, top_k=5)
        kb_context, kb_time = RAGService.search_knowledge_base(message, top_k=5)
        search_time = conv_time + kb_time
        timing_info["vector_search"] = round(search_time * 1000, 2)  # Convert to milliseconds
        timing_info["vector_search_func"] = "RAGService.search_similar + RAGService.search_knowledge_base"

        
        # ترکیب نتایج
        if kb_context and conv_context:

            rag_context = f"{kb_context}\n---\n{conv_context}"
        elif kb_context:
            rag_context = kb_context
        else:
            rag_context = conv_context
        rag_context = f"شروع جستجو برداری\n{rag_context}\n پایان جستجو برداری"
        if progress_callback:
            found_count = len(rag_context.split("\n---\n")) if rag_context else 0
            details = f"{found_count} مورد مشابه یافت شد" if rag_context else "مورد مشابهی یافت نشد"
            progress_callback("تبدیل به وکتور و جستجوی مشابهت", search_time, details)
        
        if cls.RAG_TEST_MODE:
            return (rag_context or "RAG empty", timing_info)

        # Step 3: ساخت prompt
        step_start = time.time()
        prompt = cls.build_prompt(message, rag_context)
        prompt_time = time.time() - step_start
        if progress_callback:
            progress_callback("ساخت prompt", prompt_time, prompt)

        # Step 4: تولید پاسخ توسط LLM
        step_start = time.time()
        response, llm_timing_info = LLMService.generate_response(prompt)
        llm_time = time.time() - step_start
        # ذخیره زمان‌های تفکیک شده LLM
        timing_info["llm_preparation"] = llm_timing_info.get("llm_preparation", 0)
        timing_info["llm_processing"] = llm_timing_info.get("llm_processing", 0)
        timing_info["llm_total"] = llm_timing_info.get("llm_total", round(llm_time * 1000, 2))
        timing_info["llm_func"] = "LLMService.generate_response"
        timing_info["llm_preparation_func"] = llm_timing_info.get("llm_preparation_func", "LLMService._client()")
        timing_info["llm_processing_func"] = llm_timing_info.get("llm_processing_func", "Llama.__call__()")
        if progress_callback:
            progress_callback("تولید پاسخ توسط LLM", llm_time, None)

        # Step 4.5: ترکیب با ChatGPT اگر فعال باشد
        if enable_chatgpt and ChatGPTService.is_available():
            step_start = time.time()
            try:
                chatgpt_response, chatgpt_timing_info = ChatGPTService.generate_response(message, rag_context)
                chatgpt_time = time.time() - step_start
                if progress_callback:
                    progress_callback("دریافت پاسخ از ChatGPT", chatgpt_time, None)

                # ترکیب پاسخ‌ها
                combined_response = ChatGPTService.combine_responses(response, chatgpt_response)
                response = combined_response

                # اضافه کردن زمان‌های ChatGPT به timing_info
                timing_info.update(chatgpt_timing_info)
                timing_info["chatgpt_integration_time"] = round(chatgpt_time * 1000, 2)

            except Exception as e:
                # اگر ChatGPT شکست خورد، از پاسخ محلی استفاده کن
                print(f"ChatGPT integration failed: {e}")
                if progress_callback:
                    progress_callback("دریافت پاسخ از ChatGPT", time.time() - step_start, f"خطا: {str(e)}")

        # Step 5: ذخیره در دیتابیس
        step_start = time.time()
        ConversationRepository.add(
            db=db,
            user_id=user.id,
            user_message=message,
            bot_response=response,
        )
        db_time = time.time() - step_start
        if progress_callback:
            progress_callback("ذخیره در دیتابیس", db_time, None)

        # Step 6: ذخیره در RAG
        step_start = time.time()
        RAGService.add_conversation(message, response, national_id)
        rag_save_time = time.time() - step_start
        timing_info["rag_save"] = round(rag_save_time * 1000, 2)  # Convert to milliseconds
        timing_info["rag_save_func"] = "RAGService.add_conversation"
        if progress_callback:
            progress_callback("ذخیره در RAG", rag_save_time, None)

        return (response, timing_info)

    @staticmethod
    def fetch_history(db: Session, national_id: str, limit: int = 50):
        user = UserRepository.get_by_national_id(db, national_id)
        if not user:
            return []
        return ConversationRepository.fetch_history(db, user.id, limit=limit)

    @staticmethod
    def clear_history(db: Session, national_id: str) -> None:
        user = UserRepository.get_by_national_id(db, national_id)
        if not user:
            return
        ConversationRepository.clear(db, user.id)


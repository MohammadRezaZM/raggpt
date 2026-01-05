import os
import time
import json
from functools import lru_cache
from pathlib import Path
from typing import Tuple, Dict, Any

from llama_cpp import Llama
from app.core.config import settings


class LLMService:
    # مسیر فایل تنظیمات LLM
    LLM_SETTINGS_FILE = Path("./llm_settings.json")

    @staticmethod
    def get_llm_settings() -> Dict[str, Any]:
        """دریافت تنظیمات LLM از فایل یا مقادیر پیش‌فرض"""
        if LLMService.LLM_SETTINGS_FILE.exists():
            try:
                with open(LLMService.LLM_SETTINGS_FILE, 'r', encoding='utf-8') as f:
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
    @staticmethod
    def _client() -> Llama:
        """ایجاد client LLM با تنظیمات دینامیک"""
        model_path = os.path.join(
            os.getcwd(),
            "models",
            "farsi-llama2-q4_k_m-imat.gguf",
        )

        # دریافت تنظیمات فعلی
        llm_settings = LLMService.get_llm_settings()

        return Llama(
            model_path=model_path,
            n_ctx=llm_settings["n_ctx"],
            n_threads=llm_settings["n_threads"],
            n_batch=llm_settings["n_batch"],
            verbose=False,
        )

    @classmethod
    def generate_response(cls, prompt: str) -> Tuple[str, dict]:
        """
        Generate response from LLM and return response with detailed timing information.
        Returns: (response_text, timing_info)
        """
        import time

        # دریافت تنظیمات فعلی
        llm_settings = cls.get_llm_settings()

        # زمان آماده‌سازی و ارسال
        prep_start = time.time()
        llm = cls._client()  # LLMService._client()
        prep_time = time.time() - prep_start

        # زمان پردازش و دریافت
        process_start = time.time()
        output = llm(  # Llama.__call__()
            prompt,
            max_tokens=llm_settings["max_tokens"],
            temperature=llm_settings["temperature"],
            top_p=llm_settings["top_p"],
            repeat_penalty=llm_settings["repeat_penalty"],
            stop=[
                "<|user|>",
                "<|system|>",
                "<|assistant|>",
                "\nکاربر:",
                "\nمشتری:",
                "\nBot:",
                "\nدستیار:",
            ],
        )
        process_time = time.time() - process_start

        response_text = output["choices"][0]["text"].strip()

        timing_info = {
            "llm_preparation": round(prep_time * 1000, 2),  # Convert to milliseconds
            "llm_processing": round(process_time * 1000, 2),  # Convert to milliseconds
            "llm_total": round((prep_time + process_time) * 1000, 2),  # Total time
            "llm_preparation_func": "LLMService._client()",
            "llm_processing_func": "Llama.__call__()"
        }

        return (response_text, timing_info)


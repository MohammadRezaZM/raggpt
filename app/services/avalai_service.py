import requests
import time
from typing import Tuple

from app.core.config import settings


class AvalAIService:
    """
    Service for interacting with AvalAI API.
    """

    @staticmethod
    def generate_response(prompt: str) -> Tuple[str, dict]:
        """
        Generate response from AvalAI API and return response with detailed timing information.
        Returns: (response_text, timing_info)
        """
        if not settings.AVALAI_API_KEY or not settings.AVALAI_BASE_URL:
            raise ValueError("AvalAI API key or base URL not configured")

        headers = {
            "Authorization": f"Bearer {settings.AVALAI_API_KEY}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": "gpt-4o-mini",  # مدل پشتیبانی شده توسط avalai
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 150,
            "temperature": 0.3,
            "top_p": 0.9
        }

        # زمان ارسال درخواست
        request_start = time.time()

        try:
            response = requests.post(
                f"{settings.AVALAI_BASE_URL}/chat/completions",
                headers=headers,
                json=payload,
                timeout=30
            )

            request_time = time.time() - request_start

            if response.status_code != 200:
                raise Exception(f"AvalAI API error: {response.status_code} - {response.text}")

            result = response.json()

            # استخراج پاسخ
            response_text = result["choices"][0]["message"]["content"].strip()

            # محاسبه زمان‌های مختلف
            processing_time = request_time * 1000  # تبدیل به میلی‌ثانیه

            timing_info = {
                "avalai_request": round(request_time * 1000, 2),  # زمان کل درخواست
                "avalai_func": "AvalAIService.generate_response",
                "avalai_model": payload.get("model", "unknown")
            }

            return (response_text, timing_info)

        except requests.exceptions.RequestException as e:
            raise Exception(f"AvalAI API request failed: {str(e)}")
        except (KeyError, IndexError) as e:
            raise Exception(f"AvalAI API response parsing failed: {str(e)}")

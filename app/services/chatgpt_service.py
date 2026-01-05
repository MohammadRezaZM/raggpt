import openai
import time
from typing import Optional, Tuple
from app.core.config import settings


class ChatGPTService:
    """
    Service for integrating with AVALAI ChatGPT API
    """

    def __init__(self):
        if not settings.AVALAI_API_KEY:
            raise ValueError("AVALAI_API_KEY is not set in environment variables")

        self.client = openai.OpenAI(
            api_key=settings.AVALAI_API_KEY,
            base_url=settings.AVALAI_BASE_URL
        )
        self.model = settings.OPENAI_MODEL

    @classmethod
    def is_available(cls) -> bool:
        """Check if AVALAI service is available (API key is set)"""
        return bool(settings.AVALAI_API_KEY and settings.AVALAI_API_KEY != "your_avalai_api_key_here")

    @classmethod
    def generate_response(cls, message: str, context: Optional[str] = None) -> Tuple[str, dict]:
        """
        Generate response from ChatGPT

        Args:
            message: User message
            context: Optional context from RAG

        Returns:
            Tuple of (response_text, timing_info)
        """
        if not cls.is_available():
            raise ValueError("ChatGPT service is not available")

        service = cls()
        timing_info = {}

        # Build prompt for ChatGPT
        if context:
            prompt = f"""\
شما یک دستیار فارسی هستید. لطفاً به زبان فارسی پاسخ دهید.

اطلاعات زمینه (از دانش پایه و گفتگوهای قبلی):
{context}

سوال کاربر:
{message}

پاسخ شما باید:
- به زبان فارسی باشد
- مفید و مرتبط باشد
- از اطلاعات زمینه استفاده کند
"""
        else:
            prompt = f"""\
شما یک دستیار فارسی هستید. لطفاً به زبان فارسی پاسخ دهید.

سوال کاربر:
{message}
"""

        try:
            # Record start time
            start_time = time.time()

            # Call AVALAI API
            response = service.client.chat.completions.create(
                model=service.model,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                max_tokens=1000,
                temperature=0.7
            )

            # Calculate timing
            end_time = time.time()
            total_time = end_time - start_time

            response_text = response.choices[0].message.content.strip()

            timing_info = {
                "chatgpt_total": round(total_time * 1000, 2),  # Convert to milliseconds
                "chatgpt_model": service.model,
                "chatgpt_tokens": response.usage.total_tokens if response.usage else 0
            }

            return response_text, timing_info

        except Exception as e:
            raise ValueError(f"ChatGPT API error: {str(e)}")

    @classmethod
    def combine_responses(cls, local_response: str, chatgpt_response: str) -> str:
        """
        Combine local chatbot response with ChatGPT response

        Args:
            local_response: Response from local LLM
            chatgpt_response: Response from ChatGPT

        Returns:
            Combined response
        """
        # Simple combination logic - you can enhance this based on your needs
        combined = f"""\
**پاسخ چت‌بات محلی:**
{local_response}

---

**پاسخ ChatGPT:**
{chatgpt_response}

---

**پاسخ ترکیبی:**
با توجه به هر دو پاسخ بالا، پاسخ نهایی به شرح زیر است:

{chatgpt_response}

(این پاسخ ترکیبی از مدل محلی و ChatGPT است)
"""

        return combined
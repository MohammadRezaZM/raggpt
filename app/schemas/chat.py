from pydantic import BaseModel


class UserLogin(BaseModel):
    national_id: str


class ChatMessage(BaseModel):
    national_id: str
    message: str
    enable_chatgpt: bool = False


class KnowledgeIngest(BaseModel):
    """
    ورودی اینجست دانش پایه (برای ادمین یا سرویس‌های بک‌اند).
    """

    content: str
    source: str | None = None
    tags: list[str] | None = None


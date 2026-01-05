from typing import List

from sqlalchemy.orm import Session

from app.models import Conversation


class ConversationRepository:
    @staticmethod
    def fetch_history(db: Session, user_id: int, limit: int = 50) -> List[Conversation]:
        return (
            db.query(Conversation)
            .filter(Conversation.user_id == user_id)
            .order_by(Conversation.timestamp.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def add(
        db: Session,
        user_id: int,
        user_message: str,
        bot_response: str,
    ) -> Conversation:
        conv = Conversation(
            user_id=user_id,
            user_message=user_message,
            bot_response=bot_response,
        )
        db.add(conv)
        db.commit()
        db.refresh(conv)
        return conv

    @staticmethod
    def clear(db: Session, user_id: int) -> None:
        db.query(Conversation).filter(Conversation.user_id == user_id).delete()
        db.commit()


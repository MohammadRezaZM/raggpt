from sqlalchemy.orm import Session

from app.models import User


class UserRepository:
    @staticmethod
    def get_by_national_id(db: Session, national_id: str) -> User | None:
        return db.query(User).filter(User.national_id == national_id).first()

    @staticmethod
    def create(db: Session, national_id: str) -> User:
        user = User(national_id=national_id)
        db.add(user)
        db.commit()
        db.refresh(user)
        return user


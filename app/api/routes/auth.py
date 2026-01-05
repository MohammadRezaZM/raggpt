from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.repositories import UserRepository
from app.schemas import UserLogin
from app.services.chat_service import ChatService

router = APIRouter(prefix="/api", tags=["auth"])


@router.post("/login")
async def login(data: UserLogin, db: Session = Depends(get_db)):
    if not ChatService.validate_national_id(data.national_id):
        raise HTTPException(status_code=400, detail="کد ملی نامعتبر است")

    user = UserRepository.get_by_national_id(db, data.national_id)
    if not user:
        UserRepository.create(db, data.national_id)

    return {"status": "success"}


from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel
import database as models
from dependencies import get_db

router = APIRouter(prefix="/users", tags=["Users"])

class UserCreate(BaseModel):
    openid: str
    style_preference: str = "casual"

class UserResponse(UserCreate):
    id: int

    class Config:
        from_attributes = True

@router.post("/", response_model=UserResponse)
def create_or_get_user(user: UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(models.User.openid == user.openid).first()
    if db_user:
        # 更新风格偏好
        db_user.style_preference = user.style_preference
        db.commit()
        db.refresh(db_user)
        return db_user
    
    new_user = models.User(openid=user.openid, style_preference=user.style_preference)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@router.get("/{user_id}", response_model=UserResponse)
def get_user(user_id: int, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

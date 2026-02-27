from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel
import shutil
import os
import uuid
from datetime import datetime
import database as models
from dependencies import get_db
from main import PHOTOS_DIR

router = APIRouter(prefix="/photos", tags=["Photos"])

class PhotoResponse(BaseModel):
    id: int
    user_id: int
    file_path: str
    is_default: int

    class Config:
        from_attributes = True

@router.post("/upload", response_model=PhotoResponse)
async def upload_photo(
    user_id: int = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    # 验证用户
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # 生成唯一文件名并保存
    ext = file.filename.split('.')[-1] if '.' in file.filename else 'jpg'
    filename = f"{uuid.uuid4().hex}.{ext}"
    file_path = os.path.join(PHOTOS_DIR, filename)
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # 如果是该用户的第一张照片，设为默认
    existing_photos = db.query(models.Photo).filter(models.Photo.user_id == user_id).count()
    is_default = 1 if existing_photos == 0 else 0

    # 存入数据库
    relative_path = f"photos/{filename}" # 相对路径，便于前端拼接
    new_photo = models.Photo(user_id=user_id, file_path=relative_path, is_default=is_default)
    db.add(new_photo)
    db.commit()
    db.refresh(new_photo)
    return new_photo


@router.get("/user/{user_id}", response_model=List[PhotoResponse])
def get_user_photos(user_id: int, db: Session = Depends(get_db)):
    photos = db.query(models.Photo).filter(models.Photo.user_id == user_id).order_by(models.Photo.created_at.desc()).all()
    return photos


@router.put("/{photo_id}/set-default")
def set_default_photo(photo_id: int, user_id: int, db: Session = Depends(get_db)):
    photo = db.query(models.Photo).filter(models.Photo.id == photo_id, models.Photo.user_id == user_id).first()
    if not photo:
        raise HTTPException(status_code=404, detail="Photo not found")
        
    # 取消其他照片的默认状态
    db.query(models.Photo).filter(models.Photo.user_id == user_id).update({"is_default": 0})
    # 设置当前照片为默认
    photo.is_default = 1
    db.commit()
    return {"message": "Success"}

@router.delete("/{photo_id}")
def delete_photo(photo_id: int, user_id: int, db: Session = Depends(get_db)):
    photo = db.query(models.Photo).filter(models.Photo.id == photo_id, models.Photo.user_id == user_id).first()
    if not photo:
        raise HTTPException(status_code=404, detail="Photo not found")
        
    db.delete(photo)
    db.commit()
    return {"message": "Success"}

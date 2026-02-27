from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel
import asyncio
import database as models
from dependencies import get_db

router = APIRouter(prefix="/tryon", tags=["TryOn"])

class TryOnRequest(BaseModel):
    user_id: int
    photo_id: int
    clothes_id: int

class TryOnResponse(BaseModel):
    id: int
    user_id: int
    result_path: str

    class Config:
        from_attributes = True

@router.post("/", response_model=TryOnResponse)
async def generate_tryon(request: TryOnRequest, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.id == request.user_id).first()
    photo = db.query(models.Photo).filter(models.Photo.id == request.photo_id).first()
    clothes = db.query(models.Clothes).filter(models.Clothes.id == request.clothes_id).first()
    
    if not all([user, photo, clothes]):
        raise HTTPException(status_code=400, detail="Invalid user, photo, or clothes ID")

    # 模拟 VTON 接口处理延迟 (扩散模型通常需要 5-15 秒)
    await asyncio.sleep(3)
    
    # 作为 Mock，在此阶段我们直接把衣服的图片当做试穿结果返回
    # 等后期接入真实的 VTON API，在这里替换为实际生成图像的保存路径即可
    mock_result_path = clothes.file_path
    
    new_try_on = models.TryOnHistory(
        user_id=request.user_id,
        photo_id=request.photo_id,
        clothes_id=request.clothes_id,
        result_path=mock_result_path
    )
    
    db.add(new_try_on)
    db.commit()
    db.refresh(new_try_on)
    return new_try_on

@router.get("/user/{user_id}", response_model=List[TryOnResponse])
def get_tryon_history(user_id: int, db: Session = Depends(get_db)):
    return db.query(models.TryOnHistory).filter(models.TryOnHistory.user_id == user_id).order_by(models.TryOnHistory.created_at.desc()).all()

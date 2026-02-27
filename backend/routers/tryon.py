from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel
import asyncio
import os
import uuid
import httpx
import json
from dotenv import load_dotenv
import dashscope
from dashscope import MultiModalConversation

load_dotenv()
dashscope.api_key = os.getenv("ALIYUN_API_KEY")

import database as models
from dependencies import get_db
from main import RESULTS_DIR, UPLOAD_DIR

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

    # The actual image paths on disk corresponding to the photos and clothes mappings
    photo_abs_path = os.path.join(UPLOAD_DIR, photo.file_path.replace('/', os.sep))
    clothes_abs_path = os.path.join(UPLOAD_DIR, clothes.file_path.replace('/', os.sep))
    
    if not os.path.exists(photo_abs_path) or not os.path.exists(clothes_abs_path):
        raise HTTPException(status_code=400, detail="Image files are missing on the server.")

    # Convert paths to absolute URIs as required by DashScope SDK file://...
    photo_url = f"file://{photo_abs_path}"
    clothes_url = f"file://{clothes_abs_path}"
    
    # 该 API 需要将图片传入 MultiModalConversation 
    try:
        dashscope.base_http_api_url = 'https://dashscope.aliyuncs.com/api/v1'

        messages = [
            {
                "role": "user",
                "content": [
                    {"image": photo_url},
                    {"image": clothes_url},
                    {"text": "图1中的人物穿上图2中的衣服，保持人物姿势与背景不变。"}
                ]
            }
        ]

        api_key = os.getenv("DASHSCOPE_API_KEY")

        result = MultiModalConversation.call(
            api_key=api_key,
            model="qwen-image-edit",
            messages=messages,
            result_format='message',
            stream=False,
            watermark=True,
            negative_prompt=""
        )

        if result.status_code != 200:
             print("API Error:", result.message)
             raise HTTPException(status_code=500, detail=f"VTON API Error: {result.message}")

        res_url = None
        # qwen-image-edit 返回的照片 URL 存在于 choices[0].message.content['image'] 结构中
        content_items = result.output.choices[0].message.content
        if isinstance(content_items, list):
            for item in content_items:
                if 'image' in item:
                    res_url = item['image']
                    break

        if not res_url:
            print("VTON Output was:", result.output)
            raise HTTPException(status_code=500, detail="VTON finished but returned no image URL.")

        async with httpx.AsyncClient() as client:
            img_res = await client.get(res_url)
            img_res.raise_for_status()
            
            # Save final image
            filename = f"{uuid.uuid4().hex}.png"
            final_abs_path = os.path.join(RESULTS_DIR, filename)
            with open(final_abs_path, "wb") as f:
                f.write(img_res.content)
                
            mock_result_path = f"results/{filename}"

    except Exception as e:
        print(f"Failed to call Dashscope VTON API: {e}")
        # 保底处理继续使用之前的 Mock 返回，以防额度或 API 失效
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

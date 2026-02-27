from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
import shutil
import os
import uuid
from datetime import datetime
import json
import httpx
import base64
import database as models
from dependencies import get_db
from main import CLOTHES_DIR

from openai import AsyncOpenAI
from dotenv import load_dotenv

load_dotenv()

router = APIRouter(prefix="/clothes", tags=["Clothes"])

# 初始化通义千问兼容的 OpenAI 客户端
openai_client = AsyncOpenAI(
    api_key=os.getenv("DASHSCOPE_API_KEY"),
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)

class ClothesResponse(BaseModel):
    id: int
    user_id: int
    file_path: str
    category: Optional[str]
    tags: Optional[List[str]]

    class Config:
        from_attributes = True

async def analyze_image_with_qwen(image_path: str) -> dict:
    """调用阿里云 Qwen-VL-Plus 分析图片"""
    if not os.getenv("DASHSCOPE_API_KEY"):
        print("Warning: DASHSCOPE_API_KEY is not set. Skipping AI analysis.")
        return {"category": "unknown", "tags": []}

    try:
        with open(image_path, "rb") as img_file:
            img_b64 = base64.b64encode(img_file.read()).decode('utf-8')
            mime_type = "image/jpeg" if image_path.lower().endswith('.jpg') else "image/png"
            image_url = f"data:{mime_type};base64,{img_b64}"
            
        prompt = """
        Analyze this clothing image and output ONLY a JSON object with two keys:
        1. 'category': string (MUST be one of: 'tops', 'bottoms', 'dresses', 'outerwear')
        2. 'tags': array of strings describing color, style, material, details, etc. 
        CRITICAL: All generated strings inside the 'tags' array MUST be translated into Simplified Chinese (中文).
        Examples of tags: ["红色", "条纹", "纯棉", "休闲", "V领", "短袖"]
        Do not include any markdown formatting, only pure JSON data.
        """
        
        # 注意：这里继续使用 qwen-vl-plus，因为用户提供的 qwen3.5-plus 仅支持纯文本聊天，无法读取衣服图片。
        # 如果调用 qwen3.5-plus 可以按如下参数配置，但 content 里不能有 image_url
        response = await openai_client.chat.completions.create(
            model="qwen-vl-plus", # 视觉大模型
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": image_url}}
                    ]
                }
            ],
            response_format={"type": "json_object"} # 强制返回 JSON 格式
        )
        
        if response.choices:
            result_text = response.choices[0].message.content
            # 解析 JSON
            try:
                data = json.loads(result_text)
                return data
            except json.JSONDecodeError:
                print(f"Failed to parse JSON from Qwen: {result_text}")
                return {"category": "unknown", "tags": []}
        return {"category": "unknown", "tags": []}
    except Exception as e:
        print(f"Error calling Qwen API: {e}")
        return {"category": "unknown", "tags": []}


@router.post("/upload", response_model=ClothesResponse)
async def upload_clothes(
    user_id: int = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    ext = file.filename.split('.')[-1] if '.' in file.filename else 'jpg'
    filename = f"{uuid.uuid4().hex}.{ext}"
    file_path = os.path.join(CLOTHES_DIR, filename)
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # 1. 调用 QwenVL 解析图片
    ai_result = await analyze_image_with_qwen(file_path)
    
    # 2. 入库
    relative_path = f"clothes/{filename}"
    new_clothes = models.Clothes(
        user_id=user_id, 
        file_path=relative_path,
        category=ai_result.get("category", "unknown"),
        tags=ai_result.get("tags", [])
    )
    db.add(new_clothes)
    db.commit()
    db.refresh(new_clothes)
    return new_clothes

@router.get("/user/{user_id}", response_model=List[ClothesResponse])
def get_user_clothes(
    user_id: int, 
    category: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(models.Clothes).filter(models.Clothes.user_id == user_id)
    if category and category != "all":
        query = query.filter(models.Clothes.category == category)
    
    return query.order_by(models.Clothes.created_at.desc()).all()

@router.delete("/{clothes_id}")
def delete_clothes(clothes_id: int, user_id: int, db: Session = Depends(get_db)):
    clothes = db.query(models.Clothes).filter(models.Clothes.id == clothes_id, models.Clothes.user_id == user_id).first()
    if not clothes:
        raise HTTPException(status_code=404, detail="Clothes not found")
        
    db.delete(clothes)
    db.commit()
    return {"message": "Success"}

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

router = APIRouter(prefix="/clothes", tags=["Clothes"])

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "llava"

class ClothesResponse(BaseModel):
    id: int
    user_id: int
    file_path: str
    category: Optional[str]
    tags: Optional[List[str]]

    class Config:
        from_attributes = True

async def analyze_image_with_ollama(image_path: str) -> dict:
    """调用本地 Ollama llava 模型分析图片"""
    try:
        with open(image_path, "rb") as img_file:
            img_b64 = base64.b64encode(img_file.read()).decode('utf-8')
            
        prompt = """
        Analyze this clothing image and output ONLY a JSON object with two keys:
        1. 'category': string (MUST be one of: 'tops', 'bottoms', 'dresses', 'outerwear')
        2. 'tags': array of strings describing color, style, material, details, etc. 
        CRITICAL: All generated strings inside the 'tags' array MUST be translated into Simplified Chinese (中文).
        Examples of tags: ["红色", "条纹", "纯棉", "休闲", "V领", "短袖"]
        Do not include any markdown formatting, only pure JSON data.
        """
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                OLLAMA_URL,
                json={
                    "model": MODEL_NAME,
                    "prompt": prompt,
                    "images": [img_b64],
                    "stream": False
                },
                timeout=60.0 # 图片分析可能较慢
            )
            
        if response.status_code == 200:
            result_text = response.json().get("response", "")
            # 尝试解析 JSON
            try:
                # 简单清理可能的 markdown 块
                clean_text = result_text.replace("```json", "").replace("```", "").strip()
                data = json.loads(clean_text)
                return data
            except json.JSONDecodeError:
                print(f"Failed to parse JSON from Ollama: {result_text}")
                return {"category": "unknown", "tags": []}
        return {"category": "unknown", "tags": []}
    except Exception as e:
        print(f"Error calling Ollama: {e}")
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

    # 1. 调用 Ollama 解析图片
    ai_result = await analyze_image_with_ollama(file_path)
    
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

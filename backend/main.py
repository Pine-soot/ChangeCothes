from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os
from database import engine, Base

# 初始化数据库(确保表被创建)
Base.metadata.create_all(bind=engine)

app = FastAPI(title="ChangeClothes API", version="1.0.0")

# 配置 CORS，允许小程序或本地网页调试
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 开发阶段允许所有来源
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 确保图片资源存储目录存在
UPLOAD_DIR = "uploads"
CLOTHES_DIR = os.path.join(UPLOAD_DIR, "clothes")
PHOTOS_DIR = os.path.join(UPLOAD_DIR, "photos")
RESULTS_DIR = os.path.join(UPLOAD_DIR, "results")

os.makedirs(CLOTHES_DIR, exist_ok=True)
os.makedirs(PHOTOS_DIR, exist_ok=True)
os.makedirs(RESULTS_DIR, exist_ok=True)

# 挂载静态资源路由，允许前端直接通过 http://.../static/xx/xxx 访问图片
app.mount("/static", StaticFiles(directory=UPLOAD_DIR), name="static")

from routers import users, photos, clothes, tryon

app.include_router(users.router)
app.include_router(photos.router)
app.include_router(clothes.router)
app.include_router(tryon.router)

@app.get("/")
def read_root():
    return {"message": "Welcome to Virtual Closet API"}

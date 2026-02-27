import os
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, ForeignKey, JSON
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from datetime import datetime

# 数据库文件保存在同级目录下
DATABASE_URL = "sqlite:///./closet.db"

# 创建数据库引擎
engine = create_engine(
    DATABASE_URL, 
    connect_args={"check_same_thread": False} # SQLite所必需
)

# 创建会话本地类
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 声明映射的基类
Base = declarative_base()

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    openid = Column(String, unique=True, index=True, nullable=False) # 微信唯一标识
    style_preference = Column(String, default="casual") # 风格偏好
    created_at = Column(DateTime, default=datetime.utcnow)

    # 关联
    photos = relationship("Photo", back_populates="owner")
    clothes = relationship("Clothes", back_populates="owner")
    try_ons = relationship("TryOnHistory", back_populates="owner")


class Photo(Base):
    """用户上传的全身照记录"""
    __tablename__ = "photos"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    file_path = Column(String, nullable=False) # 本地相对路径
    is_default = Column(Integer, default=0) # 是否默认全身照
    created_at = Column(DateTime, default=datetime.utcnow)

    owner = relationship("User", back_populates="photos")


class Clothes(Base):
    """录入的衣物及AI标签"""
    __tablename__ = "clothes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    file_path = Column(String, nullable=False)
    category = Column(String, nullable=True) # 上衣、裤子、裙子等大类
    tags = Column(JSON, nullable=True) # 详细特征：颜色、款式等 (由 Ollama 提供)
    created_at = Column(DateTime, default=datetime.utcnow)

    owner = relationship("User", back_populates="clothes")


class TryOnHistory(Base):
    """试穿记录/生成的上身图"""
    __tablename__ = "try_on_history"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    photo_id = Column(Integer, ForeignKey("photos.id")) # 使用的底图
    clothes_id = Column(Integer, ForeignKey("clothes.id")) # 使用的衣物
    result_path = Column(String, nullable=False) # 生成结果图路径
    created_at = Column(DateTime, default=datetime.utcnow)

    owner = relationship("User", back_populates="try_ons")

# 如果表不存在则创建
Base.metadata.create_all(bind=engine)

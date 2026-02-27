from sqlalchemy.orm import Session
from database import SessionLocal

# 获取数据库会话的依赖函数
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# 获取 backend/ 的路径
_BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 指向 backend/ 上一级（即项目根目录）下的 data 文件夹
_ROOT_DIR = os.path.dirname(_BACKEND_DIR)
DATABASE_URL = f"sqlite:///{os.path.join(_ROOT_DIR, 'data', 'pricing.db')}"

# 确保外层 data 目录存在
os.makedirs(os.path.join(_ROOT_DIR, "data"), exist_ok=True)

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

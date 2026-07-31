"""
数据库连接与 Session 依赖注入
复用 database/models.py 中已定义的 ORM 模型
"""
import sys
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

# 将 database 目录加入 sys.path，以便导入 models
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'database'))

from models import Base

# SQLite 数据库路径（相对于 asthma-core 目录）
DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'database', '儿童哮喘入血预测数据库.db')
DATABASE_URL = f"sqlite:///{DB_PATH}"

# 创建引擎（SQLite 需要check_same_thread=False）
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False  # 生产环境关闭 SQL 日志
)

# Session 工厂
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    """FastAPI 依赖注入：获取数据库 Session，请求结束后自动关闭"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

"""
应用配置：数据库路径、CORS 域名等
"""
import os

# 项目根目录（asthma-core/）
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# SQLite 数据库路径（asthma-core/../database/儿童哮喘入血预测数据库.db）
DB_PATH = os.path.join(PROJECT_ROOT, '..', 'database', '儿童哮喘入血预测数据库.db')
DATABASE_URL = f"sqlite:///{DB_PATH}"

# CORS 允许的前端域名
CORS_ORIGINS = [
    "http://localhost:5173",   # 前端开发服务器
    "http://127.0.0.1:5173",
    "http://localhost:3000",
]

# database 目录路径（用于 sys.path 导入 ORM 模型）
DATABASE_DIR = os.path.join(PROJECT_ROOT, '..', 'database')

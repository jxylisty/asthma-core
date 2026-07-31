"""
重导出 database/models.py 中的所有 ORM 模型
通过 sys.path 操作导入项目外的 database 目录中的模型定义
"""
import sys
from app.core.config import DATABASE_DIR

# 将 database 目录加入 sys.path，以便导入 models
if DATABASE_DIR not in sys.path:
    sys.path.insert(0, DATABASE_DIR)

from models import (  # noqa: E402
    Base,
    Prescription,
    Herb,
    Compound,
    Target,
    RelPrescriptionHerb,
    RelHerbCompound,
    RelCompoundTarget,
)

__all__ = [
    "Base",
    "Prescription",
    "Herb",
    "Compound",
    "Target",
    "RelPrescriptionHerb",
    "RelHerbCompound",
    "RelCompoundTarget",
]

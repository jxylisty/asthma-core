"""
化合物模块 Schema
"""
from pydantic import BaseModel
from typing import Dict, List, Optional


class HighPotentialCompound(BaseModel):
    pubchem_cid: str
    name: str
    prob_cctcm: Optional[float] = None
    prob_herb: Optional[float] = None
    avg_prob: Optional[float] = None  # (prob_cctcm + prob_herb) / 2


class HighPotentialData(BaseModel):
    items: List[HighPotentialCompound]
    total: int
    page: int
    page_size: int


class TargetBrief(BaseModel):
    id: int
    gene_symbol: str
    gene_name: Optional[str] = None
    efficacy_type: Optional[str] = None


class EfficacyRadarResponse(BaseModel):
    """化合物疗效雷达图响应（GSEA 富集分析结果）"""
    pubchem_cid: str
    compound_name: str
    gene_count: int              # 参与分析的基因数
    scores: Dict[str, int]       # {"抗炎效能": 82, "免疫调节": 65, "气道修复": 48}
    fallback: bool = False       # True 表示 GSEA 异常降级，分数为经验默认值

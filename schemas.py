"""
Pydantic 响应模型定义
统一返回格式：{"code": 200, "message": "success", "data": {...}}
"""
from pydantic import BaseModel
from typing import Any, List, Optional
from datetime import datetime


# ==================== 统一响应封装 ====================

class ResponseModel(BaseModel):
    """统一响应格式"""
    code: int = 200
    message: str = "success"
    data: Any = None


# ==================== 系统大屏模块 ====================

class StatisticsData(BaseModel):
    prescription_count: int
    herb_count: int
    compound_count: int
    target_count: int
    high_prob_compound_count: int  # prob_cctcm > 0.8


class SearchItem(BaseModel):
    id: Any
    name: str


class SearchData(BaseModel):
    prescriptions: List[SearchItem]
    herbs: List[SearchItem]
    compounds: List[SearchItem]


# ==================== 方剂模块 ====================

class PrescriptionBrief(BaseModel):
    id: int
    name: str
    core_effect: Optional[str] = None
    indication_type: Optional[str] = None


class PrescriptionListData(BaseModel):
    items: List[PrescriptionBrief]
    total: int
    page: int
    page_size: int


class HerbBrief(BaseModel):
    id: int
    name: str
    info_desc: Optional[str] = None


class PrescriptionDetailData(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    core_effect: Optional[str] = None
    indication_type: Optional[str] = None
    herbs: List[HerbBrief] = []


# Cytoscape 网络拓扑
class CytoNode(BaseModel):
    id: str
    label: str
    category: str
    prob: Optional[float] = None  # 化合物节点才有


class CytoEdge(BaseModel):
    source: str
    target: str
    category: str  # p2h / h2c / c2t
    activity: Optional[float] = None  # c2t 边才有


class NetworkData(BaseModel):
    nodes: List[CytoNode]
    edges: List[CytoEdge]


# 雷达图
class RadarItem(BaseModel):
    efficacy_type: str
    count: int


# ==================== 药材模块 ====================

class PrescriptionMini(BaseModel):
    id: int
    name: str


class HerbDetailData(BaseModel):
    id: int
    name: str
    info_desc: Optional[str] = None
    prescriptions: List[PrescriptionMini] = []


class CompoundBrief(BaseModel):
    pubchem_cid: str
    name: str
    prob_cctcm: Optional[float] = None
    prob_herb: Optional[float] = None
    blood_prob: Optional[float] = None  # COALESCE(prob_cctcm, prob_herb)


class CompoundListData(BaseModel):
    items: List[CompoundBrief]
    total: int
    page: int
    page_size: int


# ==================== 化合物模块 ====================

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

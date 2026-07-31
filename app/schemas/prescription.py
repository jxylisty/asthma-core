"""
方剂模块 Schema
"""
from pydantic import BaseModel
from typing import List, Optional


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

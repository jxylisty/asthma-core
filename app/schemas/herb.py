"""
药材模块 Schema
"""
from pydantic import BaseModel
from typing import List, Optional


class HerbListItem(BaseModel):
    """药材列表条目"""
    id: int
    name: str
    info_desc: Optional[str] = None


class HerbListData(BaseModel):
    """药材列表（分页）"""
    items: List[HerbListItem]
    total: int
    page: int
    page_size: int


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

"""
化合物与算法路由
- GET /high-potential                双模型高潜化合物（PU Learning 成果展示）
- GET /{pubchem_cid}/targets         化合物靶点列表
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func

from database import get_db
from schemas import (
    ResponseModel,
    HighPotentialCompound, HighPotentialData,
    TargetBrief
)
from models import Compound, Target, RelCompoundTarget

router = APIRouter()


@router.get("/high-potential")
async def get_high_potential_compounds(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    db: Session = Depends(get_db)
):
    """
    PU Learning 算法成果展示
    筛选双模型预测入血概率均 >= 0.85 的高潜化合物
    按双模型平均概率降序排列
    """
    # 筛选条件：prob_cctcm >= 0.85 AND prob_herb >= 0.85
    base_query = db.query(Compound).filter(
        Compound.prob_cctcm >= 0.85,
        Compound.prob_herb >= 0.85
    )

    total = base_query.count()

    # 按平均概率降序排列
    offset = (page - 1) * page_size
    compounds = base_query.order_by(
        ((Compound.prob_cctcm + Compound.prob_herb) / 2).desc()
    ).offset(offset).limit(page_size).all()

    items = [HighPotentialCompound(
        pubchem_cid=c.pubchem_cid,
        name=c.name,
        prob_cctcm=round(c.prob_cctcm, 4) if c.prob_cctcm is not None else None,
        prob_herb=round(c.prob_herb, 4) if c.prob_herb is not None else None,
        avg_prob=round((c.prob_cctcm + c.prob_herb) / 2, 4) if c.prob_cctcm is not None and c.prob_herb is not None else None
    ) for c in compounds]

    data = HighPotentialData(items=items, total=total, page=page, page_size=page_size)
    return ResponseModel(data=data)


@router.get("/{pubchem_cid}/targets")
async def get_compound_targets(
    pubchem_cid: str,
    db: Session = Depends(get_db)
):
    """获取特定化合物作用的靶点列表"""
    # 验证化合物是否存在
    compound = db.query(Compound).filter(Compound.pubchem_cid == pubchem_cid).first()
    if not compound:
        return ResponseModel(code=404, message="化合物不存在", data=None)

    # 通过 relationship 获取靶点
    targets = compound.targets

    data = [TargetBrief(
        id=t.id,
        gene_symbol=t.gene_symbol,
        gene_name=t.gene_name,
        efficacy_type=t.efficacy_type
    ) for t in targets]

    return ResponseModel(data=data)

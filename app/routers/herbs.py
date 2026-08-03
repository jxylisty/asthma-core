"""
中药材路由
- GET /                   药材列表（分页）
- GET /{id}               药材详情 + 所属方剂
- GET /{id}/compounds     药材包含的化合物列表（按入血概率降序）
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.core.db import get_db
from app.schemas import (
    ResponseModel,
    HerbListItem, HerbListData,
    HerbDetailData, PrescriptionMini,
    CompoundBrief, CompoundListData
)
from app.models.tables import Herb

router = APIRouter()


@router.get("")
async def get_herbs(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    db: Session = Depends(get_db)
):
    """获取药材列表（支持分页）"""
    total = db.query(func.count(Herb.id)).scalar()
    offset = (page - 1) * page_size

    items = db.query(Herb).offset(offset).limit(page_size).all()

    data = HerbListData(
        items=[HerbListItem(id=h.id, name=h.name, info_desc=h.info_desc) for h in items],
        total=total,
        page=page,
        page_size=page_size
    )

    return ResponseModel(data=data)


@router.get("/{herb_id}")
async def get_herb_detail(
    herb_id: int,
    db: Session = Depends(get_db)
):
    """获取单味药材详细信息 + 所属方剂列表"""
    herb = db.query(Herb).filter(Herb.id == herb_id).first()
    if not herb:
        return ResponseModel(code=404, message="药材不存在", data=None)

    # 通过 relationship 获取所属方剂
    prescriptions = herb.prescriptions

    data = HerbDetailData(
        id=herb.id,
        name=herb.name,
        info_desc=herb.info_desc,
        prescriptions=[PrescriptionMini(id=p.id, name=p.name) for p in prescriptions]
    )

    return ResponseModel(data=data)


@router.get("/{herb_id}/compounds")
async def get_herb_compounds(
    herb_id: int,
    db: Session = Depends(get_db)
):
    """
    获取该药材包含的化合物列表
    按入血概率降序排列（优先 prob_cctcm，降级 prob_herb）
    """
    herb = db.query(Herb).filter(Herb.id == herb_id).first()
    if not herb:
        return ResponseModel(code=404, message="药材不存在", data=None)

    # 通过 relationship 获取化合物
    compounds = herb.compounds

    # 构建返回数据，计算 blood_prob 并排序
    compound_items = []
    for c in compounds:
        blood_prob = c.prob_cctcm if c.prob_cctcm is not None else c.prob_herb
        compound_items.append(CompoundBrief(
            pubchem_cid=c.pubchem_cid,
            name=c.name,
            prob_cctcm=c.prob_cctcm,
            prob_herb=c.prob_herb,
            blood_prob=round(blood_prob, 4) if blood_prob is not None else None
        ))

    # 按入血概率降序排列（None 排最后）
    compound_items.sort(key=lambda x: x.blood_prob if x.blood_prob is not None else -1, reverse=True)

    data = CompoundListData(items=compound_items, total=len(compound_items), page=1, page_size=len(compound_items))
    return ResponseModel(data=data)

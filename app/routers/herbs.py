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
    keyword: str = Query("", description="名称模糊搜索"),
    db: Session = Depends(get_db)
):
    """获取药材列表（支持分页）"""
    base_query = db.query(Herb)

    if keyword.strip():
        base_query = base_query.filter(Herb.name.like(f"%{keyword}%"))

    total = db.query(func.count(Herb.id))
    if keyword.strip():
        total = base_query.count()
    else:
        total = db.query(func.count(Herb.id)).scalar()

    offset = (page - 1) * page_size

    items = base_query.offset(offset).limit(page_size).all()

    data = HerbListData(
        items=[HerbListItem(
            id=h.id, name=h.name, functions=h.functions,
            pinyin=h.pinyin, category=h.category,
            asthma_related=h.asthma_related,
            nature=h.nature, flavor=h.flavor,
            meridians=h.meridians, family=h.family,
            compound_count=h.compound_count
        ) for h in items],
        total=total,
        page=page,
        page_size=page_size
    )

    return ResponseModel(data=data)


@router.get("/{herb_id}")
async def get_herb_detail(
    herb_id: str,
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
        functions=herb.functions,
        pinyin=herb.pinyin,
        alias=herb.alias,
        latin_name=herb.latin_name,
        category=herb.category,
        category_desc=herb.category_desc,
        nature=herb.nature,
        flavor=herb.flavor,
        meridians=herb.meridians,
        medicinal_part=herb.medicinal_part,
        family=herb.family,
        dosage=herb.dosage,
        toxicity=herb.toxicity,
        contraindication=herb.contraindication,
        asthma_related=herb.asthma_related,
        asthma_functions=herb.asthma_functions,
        source=herb.source,
        characteristics=herb.characteristics,
        identification=herb.identification,
        processing=herb.processing,
        storage=herb.storage,
        image=herb.image,
        compound_count=herb.compound_count,
        prescriptions=[PrescriptionMini(id=p.id, name=p.name) for p in prescriptions]
    )

    return ResponseModel(data=data)


@router.get("/{herb_id}/compounds")
async def get_herb_compounds(
    herb_id: str,
    db: Session = Depends(get_db)
):
    """
    获取该药材包含的化合物列表
    按入血概率降序排列（V2 使用 blood_entry_probability）
    """
    herb = db.query(Herb).filter(Herb.id == herb_id).first()
    if not herb:
        return ResponseModel(code=404, message="药材不存在", data=None)

    # 通过 relationship 获取化合物
    compounds = herb.compounds

    # 构建返回数据，按入血概率降序排列
    compound_items = []
    for c in compounds:
        blood_prob = c.blood_entry_probability
        compound_items.append({
            "id": c.id,
            "name": c.name,
            "prob_cctcm": c.prob_cctcm,
            "prob_herb": c.prob_herb,
            "blood_prob": round(blood_prob, 4) if blood_prob is not None else None,
            "blood_entry_probability": round(c.blood_entry_probability, 4) if c.blood_entry_probability is not None else None,
            "mw": c.mw,
            "logp": c.logp
        })

    # 按入血概率降序排列（None 排最后）
    compound_items.sort(key=lambda x: x["blood_prob"] if x["blood_prob"] is not None else -1, reverse=True)

    return ResponseModel(data=compound_items)

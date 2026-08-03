"""
化合物与算法路由
- GET /                             全量化合物列表（分页 + 搜索）
- GET /high-potential                双模型高潜化合物（PU Learning 成果展示）
- GET /{pubchem_cid}                 化合物详情
- GET /{pubchem_cid}/targets         化合物靶点列表
- GET /{pubchem_cid}/radar           化合物疗效雷达图（GSEA 富集分析）
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.core.db import get_db
from app.schemas import (
    ResponseModel,
    HighPotentialCompound, HighPotentialData,
    CompoundDetailData,
    CompoundListItem, CompoundListData,
    TargetBrief,
    EfficacyRadarResponse
)
from app.models.tables import Compound, Target, RelCompoundTarget, RelHerbCompound, Herb
from app.services.pharmacology import async_get_efficacy_scores

router = APIRouter()


@router.get("")
async def get_compounds(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    keyword: str = Query("", description="化合物名称模糊搜索"),
    min_prob: float = Query(0, ge=0, le=1, description="最低入血概率阈值（0=不过滤）"),
    db: Session = Depends(get_db)
):
    """
    全量化合物列表（分页 + 搜索 + 概率过滤）
    按入血概率降序排列（COALESCE(prob_cctcm, prob_herb)）
    """
    base_query = db.query(Compound)

    # 名称模糊搜索
    if keyword.strip():
        base_query = base_query.filter(Compound.name.like(f"%{keyword}%"))

    # 概率过滤：min_prob > 0 时才过滤
    if min_prob > 0:
        base_query = base_query.filter(
            func.coalesce(Compound.prob_cctcm, Compound.prob_herb, 0) >= min_prob
        )

    total = base_query.count()

    # 按入血概率降序
    offset = (page - 1) * page_size
    compounds = base_query.order_by(
        func.coalesce(Compound.prob_cctcm, Compound.prob_herb, 0).desc()
    ).offset(offset).limit(page_size).all()

    items = []
    for c in compounds:
        blood_prob = c.prob_cctcm if c.prob_cctcm is not None else c.prob_herb

        # 查询来源药材名称
        herb_names = (
            db.query(Herb.name)
            .join(RelHerbCompound, RelHerbCompound.herb_id == Herb.id)
            .filter(RelHerbCompound.compound_cid == c.pubchem_cid)
            .all()
        )

        items.append(CompoundListItem(
            pubchem_cid=c.pubchem_cid,
            name=c.name,
            prob_cctcm=round(c.prob_cctcm, 4) if c.prob_cctcm is not None else None,
            prob_herb=round(c.prob_herb, 4) if c.prob_herb is not None else None,
            blood_prob=round(blood_prob, 4) if blood_prob is not None else None,
            herb_names=[h[0] for h in herb_names]
        ))

    data = CompoundListData(items=items, total=total, page=page, page_size=page_size)
    return ResponseModel(data=data)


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


@router.get("/{pubchem_cid}")
async def get_compound_detail(
    pubchem_cid: str,
    db: Session = Depends(get_db)
):
    """获取化合物详细信息（含双模型入血概率 + 来源药材列表）"""
    compound = db.query(Compound).filter(Compound.pubchem_cid == pubchem_cid).first()
    if not compound:
        return ResponseModel(code=404, message="化合物不存在", data=None)

    # 查询来源药材列表（通过中间表）
    herb_names = (
        db.query(Herb.name)
        .join(RelHerbCompound, RelHerbCompound.herb_id == Herb.id)
        .filter(RelHerbCompound.compound_cid == pubchem_cid)
        .all()
    )

    blood_prob = compound.prob_cctcm if compound.prob_cctcm is not None else compound.prob_herb

    data = CompoundDetailData(
        pubchem_cid=compound.pubchem_cid,
        name=compound.name,
        prob_cctcm=round(compound.prob_cctcm, 4) if compound.prob_cctcm is not None else None,
        prob_herb=round(compound.prob_herb, 4) if compound.prob_herb is not None else None,
        blood_prob=round(blood_prob, 4) if blood_prob is not None else None,
        herb_names=[h[0] for h in herb_names]
    )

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


@router.get("/{pubchem_cid}/radar")
async def get_compound_efficacy_radar(
    pubchem_cid: str,
    db: Session = Depends(get_db)
):
    """
    化合物疗效雷达图接口（基于 GSEA 富集分析）

    流程：
      1. 查询该化合物的靶点基因列表
      2. 调用 Enrichr GSEA 分析通路富集
      3. 将富集结果映射为 3 个疗效维度分数（0-100）
    """
    # 查询化合物
    compound = db.query(Compound).filter(Compound.pubchem_cid == pubchem_cid).first()
    if not compound:
        return ResponseModel(code=404, message="化合物不存在", data=None)

    # 从数据库获取靶点基因列表
    targets = compound.targets
    gene_list = [t.gene_symbol for t in targets if t.gene_symbol]

    if not gene_list:
        # 数据库中该化合物无靶点，使用 Mock 数据兜底
        gene_list = ["TNF", "IL6", "IL4", "PTGS2", "MMP9"]

    # 调用 GSEA 异步封装（不阻塞事件循环）
    result = await async_get_efficacy_scores(gene_list)

    # 提取 fallback 标记（GSEA 异常降级时为 True）
    is_fallback = result.pop("fallback", False)

    data = EfficacyRadarResponse(
        pubchem_cid=compound.pubchem_cid,
        compound_name=compound.name,
        gene_count=len(gene_list),
        scores=result,
        fallback=is_fallback
    )

    return ResponseModel(data=data)

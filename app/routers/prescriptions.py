"""
方剂分析路由
- GET /                   方剂列表（分页）
- GET /{id}               方剂详情 + 药材列表
- GET /{id}/network       Cytoscape.js 拓扑图数据
- GET /{id}/radar         疗效雷达图数据（GSEA 富集分析）
- GET /{id}/compounds     方剂入血化合物列表
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.core.db import get_db
from app.schemas import (
    ResponseModel,
    PrescriptionBrief, PrescriptionListData,
    PrescriptionDetailData, HerbBrief,
    CytoNode, CytoEdge, NetworkData,
    RadarItem,
    PrescriptionCompoundItem, PrescriptionCompoundsData
)
from app.models.tables import (
    Prescription, Herb, Compound, Target,
    RelPrescriptionHerb, RelHerbCompound, RelCompoundTarget
)
from app.services.pharmacology import async_get_efficacy_scores

router = APIRouter()


def _get_herbs_by_prescription(db: Session, prescription_id: int):
    """
    通过 herb_name 关联 Herb 表获取方剂下的药材列表。
    V2 的 rel_prescription_herb.herb_id 可能存的是旧数字ID，
    因此统一通过 herb_name 字段匹配 Herb.name。
    """
    herb_name_rows = (
        db.query(RelPrescriptionHerb.herb_name)
        .filter(RelPrescriptionHerb.prescription_id == prescription_id)
        .filter(RelPrescriptionHerb.herb_name.isnot(None))
        .filter(RelPrescriptionHerb.herb_name != "")
        .all()
    )
    herb_names = [r[0] for r in herb_name_rows]
    if not herb_names:
        return []
    return db.query(Herb).filter(Herb.name.in_(herb_names)).all()


@router.get("")
async def get_prescriptions(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    keyword: str = Query("", description="方剂名称模糊搜索"),
    db: Session = Depends(get_db)
):
    """获取方剂列表（支持分页 + 搜索）"""
    base_query = db.query(Prescription)

    # 名称模糊搜索
    if keyword.strip():
        base_query = base_query.filter(Prescription.name.like(f"%{keyword}%"))

    total = base_query.count()
    offset = (page - 1) * page_size

    items = base_query.offset(offset).limit(page_size).all()

    data = PrescriptionListData(
        items=[PrescriptionBrief(
            id=p.id, name=p.name,
            core_effect=p.core_effect, indication_type=p.indication_type,
            herb_count=db.query(func.count(RelPrescriptionHerb.id))
            .filter(RelPrescriptionHerb.prescription_id == p.id)
            .scalar()
        ) for p in items],
        total=total,
        page=page,
        page_size=page_size
    )

    return ResponseModel(data=data)


@router.get("/{prescription_id}")
async def get_prescription_detail(
    prescription_id: int,
    db: Session = Depends(get_db)
):
    """获取方剂基础信息 + 包含的药材列表"""
    prescription = db.query(Prescription).filter(Prescription.id == prescription_id).first()
    if not prescription:
        return ResponseModel(code=404, message="方剂不存在", data=None)

    # 通过 herb_name 关联获取药材列表（rel_prescription_herb.herb_id 可能是旧数字ID）
    herbs = _get_herbs_by_prescription(db, prescription_id)

    data = PrescriptionDetailData(
        id=prescription.id,
        name=prescription.name,
        description=prescription.description,
        core_effect=prescription.core_effect,
        indication_type=prescription.indication_type,
        herbs=[HerbBrief(id=h.id, name=h.name, functions=h.functions) for h in herbs]
    )

    return ResponseModel(data=data)


@router.get("/{prescription_id}/network")
async def get_prescription_network(
    prescription_id: int,
    min_prob: float = Query(0.7, ge=0, le=1, description="最低入血概率阈值"),
    db: Session = Depends(get_db)
):
    """
    核心拓扑图数据接口
    查询 方剂→药材→化合物→靶点 完整层级，返回 Cytoscape.js 格式
    入血概率使用 V2 的 blood_entry_probability
    """
    prescription = db.query(Prescription).filter(Prescription.id == prescription_id).first()
    if not prescription:
        return ResponseModel(code=404, message="方剂不存在", data=None)

    nodes = []
    edges = []
    node_ids = set()   # O(1) 去重
    edge_keys = set()  # O(1) 去重

    # 1. 方剂节点
    p_node_id = f"P_{prescription.id}"
    nodes.append(CytoNode(id=p_node_id, label=prescription.name, category="prescription"))
    node_ids.add(p_node_id)

    # 2. 药材节点（通过 herb_name 关联 Herb 表）
    herbs = _get_herbs_by_prescription(db, prescription_id)
    for herb in herbs:
        h_node_id = f"H_{herb.id}"
        if h_node_id not in node_ids:
            nodes.append(CytoNode(id=h_node_id, label=herb.name, category="herb"))
            node_ids.add(h_node_id)
        ek = f"{p_node_id}->{h_node_id}"
        if ek not in edge_keys:
            edges.append(CytoEdge(source=p_node_id, target=h_node_id, category="p2h"))
            edge_keys.add(ek)

        # 3. 化合物节点（通过 relationship，并过滤入血概率）
        for compound in herb.compounds:
            # V2 入血概率：blood_entry_probability
            blood_prob = compound.blood_entry_probability

            # 过滤：低于阈值的化合物跳过
            if blood_prob is None or blood_prob < min_prob:
                continue

            c_node_id = f"C_{compound.id}"
            # 避免重复节点（多味药材可能含同一化合物）
            if c_node_id not in node_ids:
                nodes.append(CytoNode(
                    id=c_node_id, label=compound.name,
                    category="compound", prob=round(blood_prob, 4)
                ))
                node_ids.add(c_node_id)
            # 避免重复边
            ek = f"{h_node_id}->{c_node_id}"
            if ek not in edge_keys:
                edges.append(CytoEdge(source=h_node_id, target=c_node_id, category="h2c"))
                edge_keys.add(ek)

            # 4. 靶点节点（通过 relationship，V2 主键为 gene）
            for target in compound.targets:
                t_node_id = f"T_{target.gene}"
                if t_node_id not in node_ids:
                    nodes.append(CytoNode(
                        id=t_node_id, label=target.gene, category="target"
                    ))
                    node_ids.add(t_node_id)
                # 避免重复边
                ek = f"{c_node_id}->{t_node_id}"
                if ek not in edge_keys:
                    edges.append(CytoEdge(source=c_node_id, target=t_node_id, category="c2t"))
                    edge_keys.add(ek)

    data = NetworkData(nodes=nodes, edges=edges)
    return ResponseModel(data=data)


@router.get("/{prescription_id}/radar")
async def get_prescription_radar(
    prescription_id: int,
    db: Session = Depends(get_db)
):
    """
    疗效雷达图数据（基于 GSEA 富集分析）

    V2 的 Target 表不再有 efficacy_type 字段，改为：
      1. 收集方剂下所有高概率入血化合物（blood_entry_probability >= 0.7）的靶点基因列表
      2. 调用 async_get_efficacy_scores 做 GSEA 分析
      3. 将 3 个疗效维度分数转为 RadarItem 列表返回
    """
    prescription = db.query(Prescription).filter(Prescription.id == prescription_id).first()
    if not prescription:
        return ResponseModel(code=404, message="方剂不存在", data=None)

    # 多表 JOIN 查询：方剂→药材→化合物→靶点，过滤高概率入血成分
    # V2：rel_prescription_herb 通过 herb_name 关联 Herb；靶点通过 compound_id/target_gene 关联
    query = (
        db.query(Target.gene)
        .join(RelCompoundTarget, RelCompoundTarget.target_gene == Target.gene)
        .join(Compound, Compound.id == RelCompoundTarget.compound_id)
        .join(RelHerbCompound, RelHerbCompound.compound_id == Compound.id)
        .join(Herb, Herb.id == RelHerbCompound.herb_id)
        .join(RelPrescriptionHerb, RelPrescriptionHerb.herb_name == Herb.name)
        .filter(RelPrescriptionHerb.prescription_id == prescription_id)
        # 入血概率过滤：blood_entry_probability >= 0.7
        .filter(func.coalesce(Compound.blood_entry_probability, 0) >= 0.7)
        .distinct()
    )

    rows = query.all()
    gene_list = [r[0] for r in rows if r[0]]

    if not gene_list:
        return ResponseModel(data=[])

    # 调用 GSEA 异步封装
    result = await async_get_efficacy_scores(gene_list)
    # 移除 fallback 标记（不属于疗效维度）
    result.pop("fallback", None)

    data = [RadarItem(efficacy_type=k, count=v) for k, v in result.items()]
    return ResponseModel(data=data)


@router.get("/{prescription_id}/compounds")
async def get_prescription_compounds(
    prescription_id: int,
    min_prob: float = Query(0.5, ge=0, le=1, description="最低入血概率阈值"),
    db: Session = Depends(get_db)
):
    """
    获取方剂下的入血化合物列表
    多表 JOIN：方剂→药材→化合物，按入血概率降序排列
    V2：rel_prescription_herb 通过 herb_name 关联 Herb
    """
    prescription = db.query(Prescription).filter(Prescription.id == prescription_id).first()
    if not prescription:
        return ResponseModel(code=404, message="方剂不存在", data=None)

    # 多表 JOIN 查询：方剂→药材→化合物
    # 概率过滤逻辑：min_prob > 0 时才过滤（NULL 概率的化合物保留，视为未预测）
    base_query = (
        db.query(
            Compound.id,
            Compound.name,
            Compound.prob_cctcm,
            Compound.prob_herb,
            Compound.blood_entry_probability,
            Herb.name.label("herb_name")
        )
        .join(RelHerbCompound, RelHerbCompound.compound_id == Compound.id)
        .join(Herb, Herb.id == RelHerbCompound.herb_id)
        .join(RelPrescriptionHerb, RelPrescriptionHerb.herb_name == Herb.name)
        .filter(RelPrescriptionHerb.prescription_id == prescription_id)
    )

    # min_prob > 0 时过滤低概率化合物（NULL 视为 0，低于阈值则排除）
    if min_prob > 0:
        base_query = base_query.filter(
            func.coalesce(Compound.blood_entry_probability, 0) >= min_prob
        )

    query = base_query.order_by(func.coalesce(Compound.blood_entry_probability, 0).desc())

    results = query.all()

    # 去重（同一化合物可能来自多味药材，保留第一个来源）
    seen = set()
    items = []
    for row in results:
        if row.id in seen:
            continue
        seen.add(row.id)
        items.append(PrescriptionCompoundItem(
            id=row.id,
            name=row.name,
            prob_cctcm=round(row.prob_cctcm, 4) if row.prob_cctcm is not None else None,
            prob_herb=round(row.prob_herb, 4) if row.prob_herb is not None else None,
            blood_prob=round(row.blood_entry_probability, 4) if row.blood_entry_probability is not None else None,
            blood_entry_probability=round(row.blood_entry_probability, 4) if row.blood_entry_probability is not None else None,
            herb_name=row.herb_name
        ))

    data = PrescriptionCompoundsData(items=items, total=len(items))
    return ResponseModel(data=data)

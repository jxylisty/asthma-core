"""
系统大屏路由
- GET /statistics  获取数据库总体统计
- GET /search      全局模糊搜索（防抖联想）
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func

from database import get_db
from schemas import ResponseModel, StatisticsData, SearchData, SearchItem

# 导入 ORM 模型（通过 database.py 已将 database/ 加入 sys.path）
from models import Prescription, Herb, Compound, Target

router = APIRouter()


@router.get("/statistics")
async def get_statistics(db: Session = Depends(get_db)):
    """获取数据库总体统计数据"""
    # 各表计数
    prescription_count = db.query(func.count(Prescription.id)).scalar()
    herb_count = db.query(func.count(Herb.id)).scalar()
    compound_count = db.query(func.count(Compound.pubchem_cid)).scalar()
    target_count = db.query(func.count(Target.id)).scalar()

    # 高入血概率化合物数量（prob_cctcm > 0.8）
    high_prob_compound_count = db.query(func.count(Compound.pubchem_cid)).filter(
        Compound.prob_cctcm > 0.8
    ).scalar()

    data = StatisticsData(
        prescription_count=prescription_count,
        herb_count=herb_count,
        compound_count=compound_count,
        target_count=target_count,
        high_prob_compound_count=high_prob_compound_count
    )

    return ResponseModel(data=data)


@router.get("/search")
async def global_search(
    keyword: str = Query("", description="搜索关键词"),
    db: Session = Depends(get_db)
):
    """
    全局模糊搜索：同时在方剂、药材、化合物三表中 LIKE 匹配
    每类最多返回 10 条，用于防抖联想下拉
    """
    if not keyword.strip():
        return ResponseModel(data=SearchData(prescriptions=[], herbs=[], compounds=[]))

    pattern = f"%{keyword}%"

    # 三表并行模糊搜索，每类限 10 条
    prescriptions = db.query(Prescription).filter(
        Prescription.name.like(pattern)
    ).limit(10).all()

    herbs = db.query(Herb).filter(
        Herb.name.like(pattern)
    ).limit(10).all()

    compounds = db.query(Compound).filter(
        Compound.name.like(pattern)
    ).limit(10).all()

    data = SearchData(
        prescriptions=[SearchItem(id=p.id, name=p.name) for p in prescriptions],
        herbs=[SearchItem(id=h.id, name=h.name) for h in herbs],
        compounds=[SearchItem(id=c.pubchem_cid, name=c.name) for c in compounds]
    )

    return ResponseModel(data=data)

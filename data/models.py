"""
SQLAlchemy 数据库模型定义
大创项目：基于入血预测的中医治疗儿童哮喘作用机制分析
作者：徐晨洋（数据库后端）
"""

from sqlalchemy import (
    Column, Integer, String, Float, Text, DateTime,
    ForeignKey, Index, UniqueConstraint
)
from sqlalchemy.orm import declarative_base, relationship
from datetime import datetime

Base = declarative_base()


# ==================== 实体表 ====================

class Prescription(Base):
    """处方表"""
    __tablename__ = 'prescription'

    id = Column(Integer, primary_key=True, autoincrement=True, comment='处方ID')
    name = Column(String(100), nullable=False, unique=True, comment='方剂名称')
    description = Column(Text, nullable=True, comment='方剂描述')
    core_effect = Column(String(200), nullable=True, comment='核心功效')
    indication_type = Column(String(200), nullable=True, comment='适用证型')
    create_time = Column(DateTime, default=datetime.now, comment='创建时间')

    # 关联关系
    herbs = relationship('Herb', secondary='rel_prescription_herb', back_populates='prescriptions')

    __table_args__ = (
        Index('idx_prescription_name', 'name'),
    )


class Herb(Base):
    """药材表"""
    __tablename__ = 'herb'

    id = Column(Integer, primary_key=True, autoincrement=True, comment='药材ID')
    name = Column(String(100), nullable=False, unique=True, comment='药材名称')
    info_desc = Column(Text, nullable=True, comment='药材基础信息')
    create_time = Column(DateTime, default=datetime.now, comment='创建时间')

    # 关联关系
    prescriptions = relationship('Prescription', secondary='rel_prescription_herb', back_populates='herbs')
    compounds = relationship('Compound', secondary='rel_herb_compound', back_populates='herbs')

    __table_args__ = (
        Index('idx_herb_name', 'name'),
    )


class Compound(Base):
    """化合物表（核心表）"""
    __tablename__ = 'compound'

    pubchem_cid = Column(String(50), primary_key=True, comment='PubChem CID（主键）')
    name = Column(String(255), nullable=False, comment='化合物名称')
    prob_cctcm = Column(Float, nullable=True, comment='ccTCM模型预测入血概率（高精度精英库）')
    prob_herb = Column(Float, nullable=True, comment='HERB模型预测入血概率（兜底库）')
    create_time = Column(DateTime, default=datetime.now, comment='创建时间')

    # 关联关系
    herbs = relationship('Herb', secondary='rel_herb_compound', back_populates='compounds')
    targets = relationship('Target', secondary='rel_compound_target', back_populates='compounds')

    __table_args__ = (
        Index('idx_compound_name', 'name'),
        Index('idx_compound_prob_cctcm', 'prob_cctcm'),
        Index('idx_compound_prob_herb', 'prob_herb'),
    )


class Target(Base):
    """靶点基因表"""
    __tablename__ = 'target'

    id = Column(Integer, primary_key=True, autoincrement=True, comment='靶点ID')
    gene_symbol = Column(String(50), nullable=False, unique=True, comment='基因符号（如TNF）')
    gene_name = Column(String(255), nullable=True, comment='基因全称')
    efficacy_type = Column(String(100), nullable=True, comment='疗效类型（抗炎/平喘/免疫等）')
    create_time = Column(DateTime, default=datetime.now, comment='创建时间')

    # 关联关系
    compounds = relationship('Compound', secondary='rel_compound_target', back_populates='targets')

    __table_args__ = (
        Index('idx_target_gene_symbol', 'gene_symbol'),
        Index('idx_target_efficacy_type', 'efficacy_type'),
    )


# ==================== 关联表（多对多） ====================

class RelPrescriptionHerb(Base):
    """处方-药材 关联表"""
    __tablename__ = 'rel_prescription_herb'

    id = Column(Integer, primary_key=True, autoincrement=True)
    prescription_id = Column(Integer, ForeignKey('prescription.id', ondelete='CASCADE'), nullable=False)
    herb_id = Column(Integer, ForeignKey('herb.id', ondelete='CASCADE'), nullable=False)

    __table_args__ = (
        UniqueConstraint('prescription_id', 'herb_id', name='uk_prescription_herb'),
        Index('idx_rel_ph_prescription', 'prescription_id'),
        Index('idx_rel_ph_herb', 'herb_id'),
    )


class RelHerbCompound(Base):
    """药材-化合物 关联表"""
    __tablename__ = 'rel_herb_compound'

    id = Column(Integer, primary_key=True, autoincrement=True)
    herb_id = Column(Integer, ForeignKey('herb.id', ondelete='CASCADE'), nullable=False)
    compound_cid = Column(String(50), ForeignKey('compound.pubchem_cid', ondelete='CASCADE'), nullable=False)
    content = Column(Float, nullable=True, comment='含量（可选）')

    __table_args__ = (
        UniqueConstraint('herb_id', 'compound_cid', name='uk_herb_compound'),
        Index('idx_rel_hc_herb', 'herb_id'),
        Index('idx_rel_hc_compound', 'compound_cid'),
    )


class RelCompoundTarget(Base):
    """化合物-靶点 关联表"""
    __tablename__ = 'rel_compound_target'

    id = Column(Integer, primary_key=True, autoincrement=True)
    compound_cid = Column(String(50), ForeignKey('compound.pubchem_cid', ondelete='CASCADE'), nullable=False)
    target_id = Column(Integer, ForeignKey('target.id', ondelete='CASCADE'), nullable=False)

    __table_args__ = (
        UniqueConstraint('compound_cid', 'target_id', name='uk_compound_target'),
        Index('idx_rel_ct_compound', 'compound_cid'),
        Index('idx_rel_ct_target', 'target_id'),
    )


if __name__ == '__main__':
    # 测试：创建所有表
    from sqlalchemy import create_engine
    engine = create_engine('sqlite:///test.db', echo=True)
    Base.metadata.create_all(engine)
    print("✅ 所有表创建成功！")

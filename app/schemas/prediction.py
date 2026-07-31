"""
预测模块 Schema
"""
from pydantic import BaseModel
from typing import List, Optional


class FeatureFieldInfo(BaseModel):
    """单个特征字段描述，供前端动态渲染表单"""
    name: str           # 字段名（英文）
    label: str          # 中文显示名
    unit: Optional[str] = None  # 单位
    default: Optional[float] = None  # 默认值/参考值


class ModelInfoData(BaseModel):
    """模型信息 + 特征列表，供前端动态生成输入表单"""
    model_name: str
    description: str
    feature_count: int
    features: List[FeatureFieldInfo]


class PredictRequest(BaseModel):
    """预测请求：化合物名 + 特征字典"""
    compound_name: str
    features: dict  # {特征名: 数值}


class PredictResultData(BaseModel):
    """预测结果"""
    compound_name: str
    model_name: str
    probability: float  # 入血概率 [0, 1]
    level: str          # 高/中/低
    features_used: List[str]  # 实际使用的特征列

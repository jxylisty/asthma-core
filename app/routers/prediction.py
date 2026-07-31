"""
入血预测路由
- GET  /models         获取模型列表及特征描述（前端动态渲染表单）
- POST /predict/cctcm  ccTCM 模型预测
- POST /predict/herb   HERB 模型预测
"""
from fastapi import APIRouter
from app.schemas import (
    ResponseModel, FeatureFieldInfo, ModelInfoData,
    PredictRequest, PredictResultData
)
from app.services.ml import (
    predict_cctcm, predict_herb,
    CCTCM_FEATURE_COLS, HERB_FEATURE_COLS
)

router = APIRouter()


# ==================== 特征中文映射 ====================

CCTCM_FEATURE_LABELS = {
    'LogS': ('LogS（溶解度）', 'log mol/L'),
    'LogD': ('LogD（分布系数）', 'pH7.4'),
    'LogP': ('LogP（脂水分配系数）', ''),
    'Pgp-inhibitor': ('P-糖蛋白抑制剂', '0/1'),
    'Pgp-substrate': ('P-糖蛋白底物', '0/1'),
    'F(20%)': ('20%吸收分数', '%'),
    'Caco-2 Permeability': ('Caco-2 渗透性', 'cm/s'),
    'MDCK Permeability (cm/s)': ('MDCK 渗透性', 'cm/s'),
    'Num. H-bond acceptors': ('氢键受体数', ''),
    'Num. H-bond donors': ('氢键供体数', ''),
    'TPSA': ('拓扑极性表面积', 'Å²'),
    'Num. Rotatable bonds': ('可旋转键数', ''),
    'Num. Rings': ('环数', ''),
    'MaxRing': ('最大环大小', ''),
    'nHet': ('杂原子数', ''),
    'fChar': ('形式电荷', ''),
    'nRig': ('刚性键数', ''),
    'Flex': ('柔韧性', ''),
    'nStereo': ('立体中心数', ''),
}

HERB_FEATURE_LABELS = {
    'MolWt': ('分子量', 'Da'),
    'NumHAcceptors': ('氢键受体数', ''),
    'NumHDonors': ('氢键供体数', ''),
    'MolLogP': ('LogP', ''),
    'NumRotatableBonds': ('可旋转键数', ''),
    'Drug_likeness': ('类药性评分', ''),
    'OB_score': ('口服生物利用度评分', ''),
}


def prob_to_level(prob: float) -> str:
    """概率转等级标签"""
    if prob >= 0.85:
        return "高"
    elif prob >= 0.5:
        return "中"
    else:
        return "低"


@router.get("/models")
async def get_model_info():
    """
    获取两个 PU Learning 模型的信息及特征描述
    前端据此动态渲染输入表单
    """
    cctcm_features = [
        FeatureFieldInfo(
            name=col,
            label=CCTCM_FEATURE_LABELS.get(col, (col, ''))[0],
            unit=CCTCM_FEATURE_LABELS.get(col, (col, ''))[1] or None,
        )
        for col in CCTCM_FEATURE_COLS
    ]

    herb_features = [
        FeatureFieldInfo(
            name=col,
            label=HERB_FEATURE_LABELS.get(col, (col, ''))[0],
            unit=HERB_FEATURE_LABELS.get(col, (col, ''))[1] or None,
        )
        for col in HERB_FEATURE_COLS
    ]

    data = [
        ModelInfoData(
            model_name="cctcm",
            description="ccTCM 三表融合 PU Learning 模型（19维特征，对称抽样 1:1）",
            feature_count=len(CCTCM_FEATURE_COLS),
            features=cctcm_features
        ),
        ModelInfoData(
            model_name="herb",
            description="HERB 中药数据库 PU Learning 模型（7维特征，非对称抽样 1:3）",
            feature_count=len(HERB_FEATURE_COLS),
            features=herb_features
        )
    ]

    return ResponseModel(data=data)


@router.post("/predict/cctcm")
async def predict_with_cctcm(req: PredictRequest):
    """
    使用 ccTCM PU Learning 模型预测未知化合物的入血概率
    用户需填写 19 个特征值，未填写的特征将使用训练集中位数填补
    """
    try:
        prob = predict_cctcm(req.features)
    except Exception as e:
        return ResponseModel(code=500, message=f"ccTCM 模型预测失败: {str(e)}", data=None)

    data = PredictResultData(
        compound_name=req.compound_name,
        model_name="ccTCM PU Learning",
        probability=round(prob, 4),
        level=prob_to_level(prob),
        features_used=list(req.features.keys())
    )

    return ResponseModel(data=data)


@router.post("/predict/herb")
async def predict_with_herb(req: PredictRequest):
    """
    使用 HERB PU Learning 模型预测未知化合物的入血概率
    用户需填写 7 个特征值，未填写的特征将使用训练集中位数填补
    """
    try:
        prob = predict_herb(req.features)
    except Exception as e:
        return ResponseModel(code=500, message=f"HERB 模型预测失败: {str(e)}", data=None)

    data = PredictResultData(
        compound_name=req.compound_name,
        model_name="HERB PU Learning",
        probability=round(prob, 4),
        level=prob_to_level(prob),
        features_used=list(req.features.keys())
    )

    return ResponseModel(data=data)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

# 配置 CORS 跨域，允许前端访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # 前端地址
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/prescriptions/{prescription_name}")
async def get_prescription(prescription_name: str):
    """
    获取方剂数据（Mock 数据）
    """
    mock_data = {
        "prescription_name": prescription_name,
        "total_ingredients": 12,
        "blood_ingredients": 8,
        "radar_data": {
            "anti_inflammatory": 85,
            "anti_asthmatic": 90,
            "immune_regulation": 75,
            "anti_allergic": 80,
            "phlegm_resolving": 88
        }
    }
    return mock_data

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
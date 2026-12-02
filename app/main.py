from fastapi import FastAPI

from app.api.routes.health import router as health_router
from app.api.routes.costing import router as costing_router
from app.api.routes.imports import router as imports_router


app = FastAPI(
    title="SufraCost API",
    description="Recipe Costing and Supplier Price Intelligence",
    version="0.1.0",
)

app.include_router(health_router)
app.include_router(costing_router)
app.include_router(imports_router)


@app.get("/", tags=["System"])
def root():
    return {
        "message": "Welcome to SufraCost API",
        "docs": "/docs",
    }

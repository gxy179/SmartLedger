from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from .database import engine, Base
from .routers import dashboard, upload, reports

app = FastAPI(title="SmartLedger", description="智能财务数据分析平台", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="app/static"), name="static")

app.include_router(dashboard.router)
app.include_router(upload.router)
app.include_router(reports.router)


@app.on_event("startup")
async def startup():
    Base.metadata.create_all(bind=engine)

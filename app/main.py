from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import auth, wallet, categories, periods, records, planning, simulation, dashboard

app = FastAPI(
    title="Budget Backend API",
    version="1.0.0",
    description="Бэкенд для приложения личного бюджетирования",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(wallet.router)
app.include_router(categories.router)
app.include_router(periods.router)
app.include_router(records.router)
app.include_router(planning.router)
app.include_router(simulation.router)
app.include_router(dashboard.router)


@app.get("/", tags=["health"])
async def root():
    return {"status": "ok", "message": "Budget Backend is running"}


@app.get("/health", tags=["health"])
async def health():
    return {"status": "healthy"}

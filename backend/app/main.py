from fastapi import FastAPI

from app.api.health import router as health_router
from app.api.home import router as home_router

app = FastAPI(title="PaperGraph")
app.include_router(health_router)
app.include_router(home_router)

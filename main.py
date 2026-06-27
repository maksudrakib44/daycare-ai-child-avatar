import uvicorn
from fastapi import FastAPI
from config import settings
from app.onboard_avatar.router import router as avatar_router

app = FastAPI(
    title="AI Avatar Onboarding Engine (State-Driven)",
    description="Backend microservice generating specific multi-emotion 3D avatars for children based on parent uploads.",
    version="1.1.0"
)

app.include_router(avatar_router, prefix="/api/v1")


@app.get("/", tags=["Root"])
def read_root():
    return {"status": "healthy", "service": "State-Driven AI Avatar Server"}

if __name__ == "__main__":

    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True
    )
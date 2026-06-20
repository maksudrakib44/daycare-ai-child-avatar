import uvicorn
from fastapi import FastAPI
from config import settings
from app.onboard_avatar.router import router as avatar_router

app = FastAPI(
    title="AI Avatar Onboarding Engine",
    description="Backend microservice mapping human images into 3D Pixar character templates matching exact expressions and attire.",
    version="1.0.0"
)

# Include the onboarding routing group seamlessly
app.include_router(avatar_router, prefix="/api/v1")

@app.get("/", tags=["Root"])
def read_root():
    return {"status": "healthy", "service": "AI Avatar Processing Server"}

if __name__ == "__main__":
    # CHANGED: 'main.py:app' corrected to 'main:app'
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True
    )
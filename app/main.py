from motor.motor_asyncio import AsyncIOMotorClient
from fastapi import FastAPI
from app.routes import routes
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="Paytm Pivot Renewal API",
    description="Week-wise & Month-wise Renewal Analytics",
    version="1.0.0"
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Frontend dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# Register routes
app.include_router(routes)

# Root health check
@app.get("/")
async def root():
    return {
        "status": "API is running",
        "service": "Paytm Renewal Analytics"
    }


from contextlib import asynccontextmanager

from fastapi import FastAPI
from apscheduler.schedulers.background import BackgroundScheduler
from app.api.chat import router as chat_router
from fastapi.middleware.cors import CORSMiddleware

@asynccontextmanager
async def lifespan(app: FastAPI):

    # Import website monitoring function
    from app.rag.website_monitor import monitor_website

    scheduler = BackgroundScheduler(
        timezone="Asia/Kolkata"
    )

    # Run website monitoring every 12 hours
    scheduler.add_job(
        monitor_website,
        trigger="interval",
        hours=12,
        id="website_monitor",
        max_instances=1,
        coalesce=True,
        misfire_grace_time=3600
    )

    scheduler.start()

    print("Website monitoring scheduler started!")

    yield

    scheduler.shutdown(wait=False)

    print("Website monitoring scheduler stopped!")


app = FastAPI(
    title="SCA Institute Chatbot",
    description="RAG-based Institute Website Chatbot API",
    version="1.0.0",
    lifespan=lifespan
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500",
        "https://sca-institute-frontend.onrender.com"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat_router)


@app.get("/")
def home():
    return {
        "message": "SCA Chatbot API is running!"
    }

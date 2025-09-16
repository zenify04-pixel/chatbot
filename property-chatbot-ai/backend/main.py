"""
Property Chatbot AI - Main FastAPI Application
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import uvicorn
import os
from dotenv import load_dotenv

from .routers import chatbot, leads, properties
from .database import engine, Base
from .config import settings

# Load environment variables
load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    print("Starting up Property Chatbot AI...")
    # Create database tables
    Base.metadata.create_all(bind=engine)
    yield
    # Shutdown
    print("Shutting down Property Chatbot AI...")


app = FastAPI(
    title="Property Chatbot AI API",
    description="A hybrid chatbot that combines structured lead capture with AI-powered property recommendations",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(chatbot.router, prefix="/api/v1/chat", tags=["chatbot"])
app.include_router(leads.router, prefix="/api/v1/leads", tags=["leads"])
app.include_router(properties.router, prefix="/api/v1/properties", tags=["properties"])


@app.get("/")
async def root():
    return {
        "message": "Welcome to Property Chatbot AI API",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy", "message": "API is running"}


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )
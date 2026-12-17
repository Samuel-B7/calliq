
from fastapi import FastAPI

app = FastAPI(
    title="CallIQ API",
    description="AI-powered Call Intelligence Platform",
    version="0.1.0",
)


@app.get("/")
def root():
    return {
        "message": "Welcome to CallIQ API",
        "status": "running",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }

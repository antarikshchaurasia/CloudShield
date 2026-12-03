import os
import random
import time
from fastapi import FastAPI, Response, status
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="CloudShield Monitored Test Application",
    version="1.0.0",
    description="Instrumented microservice simulating cloud workloads, failures, and Prometheus metrics",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def read_root():
    return {
        "service": "CloudShield-Monitored-Test-App",
        "status": "running",
        "endpoints": ["/health", "/metrics"],
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "CloudShield-Monitored-Test-App",
    }

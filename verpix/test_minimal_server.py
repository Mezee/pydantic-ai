#!/usr/bin/env python3

"""Minimal server test to isolate networking issues."""

import uvicorn
import sys
import os
from fastapi import FastAPI
from fastapi.responses import JSONResponse

# Set working directory
os.chdir('/Users/chimeziechris-ike/Developer/pydantic-ai/.conductor/cheyenne/verpix')
sys.path.insert(0, '/Users/chimeziechris-ike/Developer/pydantic-ai/.conductor/cheyenne/verpix')

# Create minimal FastAPI app
app = FastAPI(title="Verpix Minimal Test")

@app.get("/")
async def root():
    return {"message": "Verpix server is running!", "status": "success"}

@app.get("/test")
async def test():
    return {"test": "API endpoints working", "system": "operational"}

@app.get("/health")
async def health():
    return {"status": "healthy", "server": "running"}

if __name__ == "__main__":
    print("🧪 MINIMAL SERVER TEST")
    print("Testing basic HTTP connectivity...")
    print("URL: http://localhost:8091")
    
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8091,
        log_level="info"
    )
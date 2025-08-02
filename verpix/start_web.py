#!/usr/bin/env python3

"""Start the Verpix web control panel."""

import uvicorn
import asyncio
import os
from verpix.web.app import app

def main():
    """Start the web server."""
    print("🚀 Starting Verpix Web Control Panel...")
    print("=" * 50)
    
    # Set working directory for static files
    os.chdir('/Users/chimeziechris-ike/Developer/pydantic-ai/.conductor/cheyenne/verpix')
    
    print("📂 Working directory:", os.getcwd())
    print("🌐 Starting server on http://localhost:8080")
    print("🎯 Dashboard will be available at: http://localhost:8080")
    print("📊 API status endpoint: http://localhost:8080/api/status")
    print("=" * 50)
    
    # Start the server
    uvicorn.run(
        app, 
        host="127.0.0.1", 
        port=8080, 
        log_level="info",
        access_log=True
    )

if __name__ == "__main__":
    main()
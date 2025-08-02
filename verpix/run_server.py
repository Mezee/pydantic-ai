#!/usr/bin/env python3

"""Production server startup for Verpix web control panel."""

import uvicorn
import os
import sys
import asyncio

# Add current directory to Python path
sys.path.insert(0, '/Users/chimeziechris-ike/Developer/pydantic-ai/.conductor/cheyenne/verpix')

# Set working directory
os.chdir('/Users/chimeziechris-ike/Developer/pydantic-ai/.conductor/cheyenne/verpix')

def main():
    """Start the production web server."""
    print("🚀 VERPIX PRODUCTION WEB SERVER")
    print("=" * 50)
    print(f"📂 Working Directory: {os.getcwd()}")
    print(f"🐍 Python Path: {sys.path[0]}")
    print("🌐 Server Details:")
    print("   - Host: 0.0.0.0 (all interfaces)")
    print("   - Port: 8090")
    print("   - URL: http://localhost:8090")
    print("   - Dashboard: http://localhost:8090/")
    print("   - API: http://localhost:8090/api/status")
    print("=" * 50)
    
    try:
        # Import after setting up paths
        from verpix.web.app import app
        
        # Start server on all interfaces
        uvicorn.run(
            app,
            host="0.0.0.0",  # Bind to all interfaces
            port=8090,
            log_level="info",
            access_log=True,
            reload=False,
            workers=1
        )
    except Exception as e:
        print(f"❌ Failed to start server: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
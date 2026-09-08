#!/usr/bin/env python3
"""
Web-based Survey Analysis System
Run this script to start the web interface
"""

import os
import sys
from app import app

def main():
    print("🌐 Starting Survey Analysis Web Interface...")
    print("=" * 50)
    print("📊 Survey Analysis System - Web Version")
    print("🚀 Server starting...")
    print("📱 Open your browser and go to: http://localhost:3000")
    print("🛑 Press Ctrl+C to stop the server")
    print("=" * 50)
    
    try:
        app.run(debug=False, host='0.0.0.0', port=3000)
    except KeyboardInterrupt:
        print("\n🛑 Server stopped by user")
    except Exception as e:
        print(f"❌ Error starting server: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()

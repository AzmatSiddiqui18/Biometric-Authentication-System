"""
Face Recognition System - Main Entry Point
A secure and robust face authentication system with advanced incident response
"""

import sys
import os

# Add src directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

# Import and run the application
from app import app

if __name__ == '__main__':
    print("🚀 Starting Face Recognition System...")
    print("📁 Application files loaded from: src/")
    print("⚙️  Configuration loaded from: config/")
    print("📊 Logs will be saved to: logs/")
    print("🌐 Server starting on: http://127.0.0.1:5000")
    print("=" * 60)
    
    app.run(debug=True, port=5000)


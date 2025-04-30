"""
FinAI Backend Runner
Run with: python run.py
"""
import uvicorn
import sys
import os

# Fix Windows console encoding for emoji
os.environ["PYTHONIOENCODING"] = "utf-8"

if __name__ == "__main__":
    print("\n" + "="*50)
    print("FinAI - Fundamental Analysis Platform")
    print("="*50)
    print("\nStarting backend server...")
    print("API will be available at: http://localhost:8000")
    print("API docs at: http://localhost:8000/docs")
    print("\n" + "="*50 + "\n")
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )

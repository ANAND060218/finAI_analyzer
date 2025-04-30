"""
FinAI Backend - FastAPI Application
Main entry point for the API server
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from .database import init_db
from .routers import companies_router, analysis_router, comparison_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler"""
    # Startup
    print("[*] Initializing database...")
    init_db()
    print("[*] Loading company data map...")
    from .services.screener_fetcher import _load_slug_map
    _load_slug_map()
    print("[OK] FinAI API ready!")
    yield
    # Shutdown
    print("[*] Shutting down FinAI API...")


# Create FastAPI app
app = FastAPI(
    title="FinAI - Fundamental Analysis Platform",
    description="""
    A comprehensive fundamental analysis platform for Indian listed stocks.
    
    ## Features
    - 📊 Complete financial statements (5-10 years)
    - 📈 Auto-calculated financial ratios & scoring
    - 🚩 Red flag detection system
    - 📋 Investment summary with verdict & scores
    - ⚖️ Multi-company comparison with ranking
    
    ## Data Sources
    Uses publicly available financial data.
    For personal research and learning purposes only.
    """,
    version="1.0.0",
    lifespan=lifespan,
)

# Configure CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(companies_router)
app.include_router(analysis_router)
app.include_router(comparison_router)


@app.get("/")
async def root():
    """API root endpoint"""
    return {
        "name": "FinAI - Fundamental Analysis Platform",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
        "endpoints": {
            "search": "/companies/search?q=RELIANCE",
            "company": "/companies/{symbol}",
            "analysis": "/analysis/{symbol}",
            "comparison": "/comparison?symbols=RELIANCE,TCS,INFY",
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}

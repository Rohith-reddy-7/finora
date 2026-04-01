import logging
import time
import asyncio
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.database import Base, engine
from app.config import settings
from app.routes.dashboard import router as dashboard_router
from app.routes.expenses import router as expenses_router
from app.routes.auth import router as auth_router
from app.routes.upload import router as upload_router
from app.routes.intelligence import router as intelligence_router
from app.routes.assistant import router as assistant_router
from app.models import user, expense, audit


# Configure logging with better formatting
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# Create database tables
Base.metadata.create_all(bind=engine)


# Initialize FastAPI app with enhanced configuration
app = FastAPI(
    title="Finora – AI-Powered Preventive Financial Intelligence",
    description="Intelligent financial companion with AI categorization, risk analysis, and adaptive learning",
    version="2.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json"
)


# Add CORS middleware with specific configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Total-Count", "X-Page-Count"],
    max_age=3600,  # Cache CORS preflight for 1 hour
)


# Middleware to log API access timing and handle concurrent requests
@app.middleware("http")
async def log_access_time(request: Request, call_next):
    """Log request timing and handle concurrent requests."""
    start_time = time.time()
    request_id = request.headers.get("X-Request-ID", f"req_{int(time.time() * 1000)}")
    
    try:
        logger.info(f"[{request_id}] {request.method} {request.url.path} - Started")
        response = await call_next(request)
        process_time = (time.time() - start_time) * 1000  # Convert to milliseconds
        
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time"] = str(process_time)
        
        logger.info(f"[{request_id}] {request.method} {request.url.path} - Status: {response.status_code} - Time: {process_time:.2f}ms")
        return response
    except Exception as e:
        process_time = (time.time() - start_time) * 1000
        logger.error(f"[{request_id}] {request.method} {request.url.path} - Error: {str(e)} - Time: {process_time:.2f}ms")
        return JSONResponse(
            status_code=500,
            content={
                "detail": "Internal server error",
                "request_id": request_id,
                "error": str(e) if settings.DEBUG else "An error occurred"
            }
        )


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Handle all unhandled exceptions."""
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error",
            "error": str(exc) if settings.DEBUG else "An error occurred"
        }
    )


# Register routers with prefixes for better organization
app.include_router(auth_router, prefix="/api", tags=["Authentication"])
app.include_router(expenses_router, prefix="/api", tags=["Expenses"])
app.include_router(dashboard_router, prefix="/api", tags=["Dashboard"])
app.include_router(upload_router, prefix="/api", tags=["Upload"])
app.include_router(intelligence_router, prefix="/api", tags=["Intelligence"])
app.include_router(assistant_router, prefix="/api", tags=["Assistant"])

# Admin and audit routes
from app.routes.admin import router as admin_router
app.include_router(admin_router, prefix="/api/admin", tags=["Admin"])


# Health check endpoint with detailed status
@app.get("/health", tags=["Health"])
def health_check():
    """Health check endpoint with service status."""
    return {
        "status": "ok",
        "service": "finora",
        "version": "2.0",
        "timestamp": time.time()
    }


@app.get("/api/", tags=["Info"])
def api_info():
    """API information endpoint."""
    return {
        "name": "Finora API",
        "version": "2.0",
        "description": "AI-Powered Preventive Financial Intelligence",
        "endpoints": {
            "auth": "/api/auth",
            "expenses": "/api/expenses",
            "dashboard": "/api/dashboard",
            "upload": "/api/upload",
            "intelligence": "/api/intelligence",
            "assistant": "/api/assistant"
        }
    }


logger.info("✅ Finora API initialized successfully - Version 2.0")
logger.info(f"📚 API Documentation available at http://localhost:8000/api/docs")




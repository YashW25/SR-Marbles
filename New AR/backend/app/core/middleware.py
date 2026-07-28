import time
import uuid
import logging
from fastapi import FastAPI, Request
from starlette.middleware.cors import CORSMiddleware
from app.core.config import settings

logger = logging.getLogger(__name__)

def setup_middleware(app: FastAPI):
    # Request ID and Timing
    @app.middleware("http")
    async def add_request_id_and_timing(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        request.state.request_id = request_id
        
        start_time = time.time()
        
        try:
            response = await call_next(request)
        except Exception as e:
            logger.exception(f"Unhandled Exception in Middleware: {e}")
            from fastapi.responses import JSONResponse
            response = JSONResponse(
                status_code=500,
                content={
                    "success": False,
                    "error": {
                        "code": "INTERNAL_SERVER_ERROR",
                        "message": str(e),
                        "details": "Middleware caught unhandled crash"
                    }
                }
            )
            
        process_time = time.time() - start_time
        logger.info(
            f"{request.method} {request.url.path} "
            f"- Request ID: {request_id} "
            f"- Completed in {process_time:.4f}s"
        )
            
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time"] = str(process_time)
        return response

    # Must be added LAST to be the OUTERMOST middleware (handles exceptions thrown inside)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.BACKEND_CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

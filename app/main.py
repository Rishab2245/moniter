import time
import random
import asyncio
import structlog
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator
from prometheus_client import Counter, Histogram, Gauge
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor
from pydantic import BaseModel
import uvicorn

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

# Configure OpenTelemetry tracing
trace.set_tracer_provider(TracerProvider())
tracer = trace.get_tracer(__name__)

# OTLP exporter for Jaeger (will be configured in docker-compose)
otlp_exporter = OTLPSpanExporter(
    endpoint="http://localhost:4317",
    insecure=True,
)
span_processor = BatchSpanProcessor(otlp_exporter)
trace.get_tracer_provider().add_span_processor(span_processor)

# Create FastAPI app
app = FastAPI(
    title="Vibe Monitor Service",
    description="A simple service for monitoring demonstration",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Custom Prometheus metrics
REQUEST_COUNT = Counter(
    'vibe_service_requests_total',
    'Total number of requests',
    ['method', 'endpoint', 'status']
)

REQUEST_DURATION = Histogram(
    'vibe_service_request_duration_seconds',
    'Request duration in seconds',
    ['method', 'endpoint']
)

ACTIVE_CONNECTIONS = Gauge(
    'vibe_service_active_connections',
    'Number of active connections'
)

ERROR_COUNT = Counter(
    'vibe_service_errors_total',
    'Total number of errors',
    ['error_type']
)

# Instrument FastAPI with Prometheus
instrumentator = Instrumentator()
instrumentator.instrument(app).expose(app)

# Instrument with OpenTelemetry
FastAPIInstrumentor.instrument_app(app)
RequestsInstrumentor().instrument()

# Pydantic models
class HealthResponse(BaseModel):
    status: str
    timestamp: float
    service: str

class UserData(BaseModel):
    name: str
    email: str
    age: int

class ProcessingResponse(BaseModel):
    message: str
    processing_time: float
    user_id: str

# Middleware for custom metrics
@app.middleware("http")
async def metrics_middleware(request, call_next):
    start_time = time.time()
    
    with tracer.start_as_current_span("http_request") as span:
        span.set_attribute("http.method", request.method)
        span.set_attribute("http.url", str(request.url))
        
        ACTIVE_CONNECTIONS.inc()
        
        try:
            response = await call_next(request)
            
            # Record metrics
            duration = time.time() - start_time
            REQUEST_DURATION.labels(
                method=request.method,
                endpoint=request.url.path
            ).observe(duration)
            
            REQUEST_COUNT.labels(
                method=request.method,
                endpoint=request.url.path,
                status=response.status_code
            ).inc()
            
            span.set_attribute("http.status_code", response.status_code)
            
            logger.info(
                "Request processed",
                method=request.method,
                path=request.url.path,
                status_code=response.status_code,
                duration=duration,
                user_agent=request.headers.get("user-agent", "unknown")
            )
            
            return response
            
        except Exception as e:
            ERROR_COUNT.labels(error_type=type(e).__name__).inc()
            span.set_attribute("error", True)
            span.set_attribute("error.message", str(e))
            
            logger.error(
                "Request failed",
                method=request.method,
                path=request.url.path,
                error=str(e),
                error_type=type(e).__name__
            )
            raise
        finally:
            ACTIVE_CONNECTIONS.dec()

# API Endpoints
@app.get("/", response_model=HealthResponse)
async def root():
    """Root endpoint returning service health"""
    with tracer.start_as_current_span("root_endpoint"):
        logger.info("Root endpoint accessed")
        return HealthResponse(
            status="healthy",
            timestamp=time.time(),
            service="vibe-monitor"
        )

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    with tracer.start_as_current_span("health_check"):
        logger.info("Health check performed")
        return HealthResponse(
            status="healthy",
            timestamp=time.time(),
            service="vibe-monitor"
        )

@app.post("/users", response_model=ProcessingResponse)
async def create_user(user: UserData):
    """Create a new user with simulated processing"""
    with tracer.start_as_current_span("create_user") as span:
        span.set_attribute("user.name", user.name)
        span.set_attribute("user.age", user.age)
        
        # Simulate processing time
        processing_time = random.uniform(0.1, 2.0)
        await asyncio.sleep(processing_time)
        
        user_id = f"user_{random.randint(1000, 9999)}"
        
        logger.info(
            "User created",
            user_name=user.name,
            user_email=user.email,
            user_age=user.age,
            user_id=user_id,
            processing_time=processing_time
        )
        
        return ProcessingResponse(
            message=f"User {user.name} created successfully",
            processing_time=processing_time,
            user_id=user_id
        )

@app.get("/users/{user_id}")
async def get_user(user_id: str):
    """Get user by ID with random success/failure"""
    with tracer.start_as_current_span("get_user") as span:
        span.set_attribute("user.id", user_id)
        
        # Simulate random failures (20% chance)
        if random.random() < 0.2:
            ERROR_COUNT.labels(error_type="UserNotFound").inc()
            logger.warning("User not found", user_id=user_id)
            raise HTTPException(status_code=404, detail="User not found")
        
        # Simulate processing time
        processing_time = random.uniform(0.05, 0.5)
        time.sleep(processing_time)
        
        logger.info("User retrieved", user_id=user_id, processing_time=processing_time)
        
        return {
            "user_id": user_id,
            "name": f"User {user_id}",
            "email": f"{user_id}@example.com",
            "processing_time": processing_time
        }

@app.get("/slow")
async def slow_endpoint():
    """Intentionally slow endpoint for testing"""
    with tracer.start_as_current_span("slow_endpoint"):
        processing_time = random.uniform(3.0, 8.0)
        logger.info("Slow endpoint called", expected_duration=processing_time)
        
        time.sleep(processing_time)
        
        return {
            "message": "This was intentionally slow",
            "duration": processing_time
        }

@app.get("/error")
async def error_endpoint():
    """Endpoint that always returns an error for testing"""
    with tracer.start_as_current_span("error_endpoint"):
        ERROR_COUNT.labels(error_type="IntentionalError").inc()
        logger.error("Intentional error endpoint called")
        raise HTTPException(status_code=500, detail="This is an intentional error for testing")

@app.get("/metrics-summary")
async def metrics_summary():
    """Custom endpoint to show some internal metrics"""
    with tracer.start_as_current_span("metrics_summary"):
        logger.info("Metrics summary requested")
        return {
            "service": "vibe-monitor",
            "timestamp": time.time(),
            "message": "Check /metrics endpoint for Prometheus metrics"
        }

if __name__ == "__main__":
    import asyncio
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )


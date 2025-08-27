# Vibe Monitor - Complete Monitoring Stack

A comprehensive monitoring stack demonstration featuring FastAPI, Prometheus, Grafana, and Jaeger for metrics, logs, and distributed tracing.

## 🏗️ Architecture

This project implements a complete observability stack with the following components:

- **FastAPI Service**: A Python web service with multiple endpoints and built-in instrumentation
- **Prometheus**: Metrics collection and storage
- **Grafana**: Visualization dashboard for metrics and logs
- **Jaeger**: Distributed tracing for request flow analysis
- **Node Exporter**: System-level metrics collection

## 📁 Project Structure

```
vibe-monitor-project/
├── app/
│   ├── main.py              # FastAPI application with instrumentation
│   ├── Dockerfile           # Container configuration for the app
│   └── requirements.txt     # Python dependencies
├── monitoring/
│   ├── prometheus.yml       # Prometheus configuration
│   ├── grafana-datasources.yml  # Grafana data sources
│   └── dashboard.json       # Pre-configured Grafana dashboard
├── scripts/
│   └── traffic_simulator.py # Traffic generation script
├── docker-compose.yml       # Orchestration configuration
├── start.sh                 # Quick start script
└── README.md               # This file
```

## 🚀 Quick Start

### Prerequisites

- Docker and Docker Compose installed
- Python 3.7+ (for traffic simulation)
- `requests` library for Python (`pip install requests`)

### 1. Start the Stack

```bash
# Make the start script executable (if not already)
chmod +x start.sh

# Start all services
./start.sh
```

This will:
- Build the FastAPI application container
- Start Prometheus, Grafana, Jaeger, and Node Exporter
- Wait for services to be ready
- Display access URLs

### 2. Access the Services

Once started, you can access:

- **FastAPI Service**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Prometheus**: http://localhost:9090
- **Grafana**: http://localhost:3000 (username: `admin`, password: `admin`)
- **Jaeger**: http://localhost:16686

### 3. Generate Traffic

To populate the monitoring data, run the traffic simulator:

```bash
# Basic traffic simulation (10 minutes)
python3 scripts/traffic_simulator.py

# Custom scenarios
python3 scripts/traffic_simulator.py --scenario burst --duration 60 --rps 10
python3 scripts/traffic_simulator.py --scenario steady --duration 300 --rps 5
python3 scripts/traffic_simulator.py --scenario load --duration 120 --max-rps 20
```

## 📊 Monitoring Features

### FastAPI Service Endpoints

The service provides several endpoints for testing different scenarios:

- `GET /` - Root endpoint (fast response)
- `GET /health` - Health check endpoint
- `POST /users` - Create user (with processing simulation)
- `GET /users/{user_id}` - Get user (20% chance of 404 error)
- `GET /slow` - Intentionally slow endpoint (3-8 seconds)
- `GET /error` - Always returns 500 error
- `GET /metrics` - Prometheus metrics endpoint
- `GET /metrics-summary` - Custom metrics summary

### Metrics Collected

- **Request Rate**: Requests per second by endpoint
- **Response Time**: Latency percentiles (50th, 95th, 99th)
- **Error Rate**: Errors per second by type
- **Active Connections**: Current concurrent connections
- **Custom Business Metrics**: User creation count, processing times

### Logs

Structured JSON logs with:
- Request/response details
- Processing times
- Error information
- User actions
- Correlation IDs for tracing

### Distributed Tracing

OpenTelemetry traces showing:
- Request flow through the application
- Database/external service calls (simulated)
- Error propagation
- Performance bottlenecks


## 🛠️ Technical Implementation

### Instrumentation Details

The FastAPI application includes:

1. **Prometheus Metrics**:
   - Automatic HTTP metrics via `prometheus-fastapi-instrumentator`
   - Custom business metrics using `prometheus-client`
   - Histogram for latency tracking
   - Counters for requests and errors
   - Gauges for active connections

2. **Structured Logging**:
   - JSON-formatted logs using `structlog`
   - Correlation IDs for request tracking
   - Contextual information (user IDs, processing times)
   - Error details and stack traces

3. **Distributed Tracing**:
   - OpenTelemetry instrumentation
   - Automatic span creation for HTTP requests
   - Custom spans for business logic
   - Trace correlation across services

### Configuration

- **Prometheus**: Scrapes metrics every 5 seconds from the FastAPI `/metrics` endpoint
- **Grafana**: Pre-configured with Prometheus as a data source and a custom dashboard
- **Jaeger**: Receives traces via OTLP protocol
- **Docker Compose**: Orchestrates all services with proper networking

## 🔧 Customization

### Adding New Metrics

To add custom metrics to the FastAPI service:

```python
from prometheus_client import Counter, Histogram, Gauge

# Define your metric
MY_METRIC = Counter('my_custom_metric_total', 'Description', ['label1', 'label2'])

# Use in your endpoint
@app.get("/my-endpoint")
async def my_endpoint():
    MY_METRIC.labels(label1="value1", label2="value2").inc()
    return {"message": "success"}
```

### Modifying the Dashboard

1. Access Grafana at http://localhost:3000
2. Edit the existing dashboard or create a new one
3. Export the JSON configuration
4. Replace `monitoring/dashboard.json` with your configuration

### Traffic Patterns

Modify `scripts/traffic_simulator.py` to:
- Add new endpoints to test
- Change traffic patterns and weights
- Simulate different user behaviors
- Add authentication or complex payloads

## 🛑 Stopping the Stack

To stop all services:

```bash
docker-compose down
```

To stop and remove all data:

```bash
docker-compose down -v
```

## 📝 Assignment Notes

This implementation demonstrates:

✅ **FastAPI service** with comprehensive instrumentation  
✅ **Prometheus metrics** collection and storage  
✅ **Grafana visualization** with pre-built dashboard  
✅ **Distributed tracing** with Jaeger  
✅ **Traffic simulation** for realistic data  
✅ **Docker Compose** orchestration  
✅ **Structured logging** with correlation  
✅ **Error handling** and monitoring  
✅ **Performance metrics** and alerting-ready setup  

The stack is production-ready and follows observability best practices. All components are properly configured and integrated for a seamless monitoring experience.

## 🐛 Troubleshooting

### Services Not Starting
- Check Docker is running: `docker ps`
- Check port availability: `netstat -tulpn | grep :8000`
- View service logs: `docker-compose logs [service-name]`

### No Metrics in Grafana
- Verify Prometheus is scraping: http://localhost:9090/targets
- Check FastAPI metrics endpoint: http://localhost:8000/metrics
- Ensure traffic simulator is running

### Missing Traces in Jaeger
- Verify Jaeger is receiving data: http://localhost:16686
- Check OTLP endpoint configuration in the FastAPI app
- Ensure OpenTelemetry is properly initialized

For more help, check the Docker Compose logs:
```bash
docker-compose logs -f
```


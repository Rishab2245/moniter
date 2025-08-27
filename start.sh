#!/bin/bash

echo "🚀 Starting Vibe Monitor Stack..."

# Check if Docker and Docker Compose are available
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

# Stop any existing containers
echo "🧹 Cleaning up existing containers..."
docker-compose down

# Build and start all services
echo "🏗️  Building and starting services..."
docker-compose up --build -d

# Wait for services to be ready
echo "⏳ Waiting for services to start..."
sleep 30

# Check service health
echo "🔍 Checking service health..."

# Check FastAPI service
if curl -s http://localhost:8000/health > /dev/null; then
    echo "✅ FastAPI service is running on http://localhost:8000"
else
    echo "❌ FastAPI service is not responding"
fi

# Check Prometheus
if curl -s http://localhost:9090/-/healthy > /dev/null; then
    echo "✅ Prometheus is running on http://localhost:9090"
else
    echo "❌ Prometheus is not responding"
fi

# Check Grafana
if curl -s http://localhost:3000/api/health > /dev/null; then
    echo "✅ Grafana is running on http://localhost:3000"
else
    echo "❌ Grafana is not responding"
fi

# Check Jaeger
if curl -s http://localhost:16686/api/services > /dev/null; then
    echo "✅ Jaeger is running on http://localhost:16686"
else
    echo "❌ Jaeger is not responding"
fi

echo ""
echo "🎯 Services are ready!"
echo ""
echo "📊 Access URLs:"
echo "   FastAPI Service: http://localhost:8000"
echo "   FastAPI Docs:    http://localhost:8000/docs"
echo "   Prometheus:      http://localhost:9090"
echo "   Grafana:         http://localhost:3000 (admin/admin)"
echo "   Jaeger:          http://localhost:16686"
echo ""
echo "🚦 To generate traffic, run:"
echo "   python scripts/traffic_simulator.py"
echo ""
echo "🛑 To stop all services, run:"
echo "   docker-compose down"


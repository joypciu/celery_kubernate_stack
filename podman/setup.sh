#!/usr/bin/env bash
# Multi-Container App Setup with Podman (Linux/Mac)

set -e

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "=== Multi-Container App Setup with Podman ==="
echo ""

echo "[1/5] Creating Podman network..."
podman network create app-network 2>/dev/null || echo "Network already exists, continuing..."

echo ""
echo "[2/5] Starting Redis container..."
podman run -d --name redis -p 6379:6379 -v redis_data:/data --network app-network redis:7-alpine redis-server --appendonly yes --save 60 1

echo ""
echo "[3/5] Building API image..."
cd "$PROJECT_DIR/api"
podman build -f Containerfile -t api:latest .

echo ""
echo "[4/5] Building Celery Worker image..."
cd "$PROJECT_DIR/celery_worker"
podman build -f Containerfile -t celery-worker:latest .

echo ""
echo "[5/5] Building Nginx Proxy image..."
cd "$PROJECT_DIR/nginx"
podman build -f Containerfile -t nginx-proxy:latest .

echo ""
echo "=== Starting containers ==="

cd "$PROJECT_DIR/podman"

podman run -d --name api -p 8000:8000 -e REDIS_HOST=redis -e REDIS_PORT=6379 -e REDIS_DB=0 -e GUNICORN_WORKERS=4 -e DB_TYPE=sqlite -v api_data:/app/data --network app-network api:latest

echo "Waiting for API to be healthy..."
for i in $(seq 1 30); do
    if curl -sf http://localhost:8000/health > /dev/null 2>&1; then
        break
    fi
    sleep 1
done

podman run -d --name celery-worker -e REDIS_HOST=redis -e REDIS_PORT=6379 -e REDIS_DB=1 --network app-network celery-worker:latest
podman run -d --name celery-worker-heavy -e REDIS_HOST=redis -e REDIS_PORT=6379 -e REDIS_DB=1 --network app-network celery-worker:latest celery -A celery_app.celery_app worker --loglevel=info --concurrency=2 -Q heavy,batch
podman run -d --name nginx -p 80:80 --network app-network nginx-proxy:latest

echo ""
echo "=== Setup Complete! ==="
echo ""
echo "Services running at:"
echo "  - Nginx Proxy:    http://localhost:80"
echo "  - API:            http://localhost:8000"
echo "  - Redis:          localhost:6379"
echo ""
echo "API Documentation:"
echo "  - Swagger UI:     http://localhost:8000/docs"
echo "  - OpenAPI JSON:   http://localhost:8000/openapi.json"
echo ""
echo "API Endpoints:"
echo "  - v1 items:       http://localhost:8000/api/v1/items"
echo "  - v2 items:       http://localhost:8000/api/v2/items"
echo "  - v2 batch:       http://localhost:8000/api/v2/items/batch"
echo "  - Health:         http://localhost:8000/health"
echo "  - Detailed Health:http://localhost:8000/health/detailed"
echo ""
echo "To stop all containers:"
echo "  podman stop redis api celery-worker celery-worker-heavy nginx"
echo ""
echo "To remove all containers:"
echo "  podman rm redis api celery-worker celery-worker-heavy nginx"

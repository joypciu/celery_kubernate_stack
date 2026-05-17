# Multi-Container App Setup with Podman (Windows PowerShell)

Write-Host "=== Multi-Container App Setup with Podman ===" -ForegroundColor Cyan

$ProjectDir = Split-Path -Parent $PSScriptRoot

Write-Host ""
Write-Host "[1/5] Creating Podman network..." -ForegroundColor Yellow
podman network create app-network 2>$null
if ($LASTEXITCODE -ne 0) { Write-Host "Network already exists, continuing..." -ForegroundColor Gray }

Write-Host ""
Write-Host "[2/5] Starting Redis container..." -ForegroundColor Yellow
podman run -d --name redis -p 6379:6379 -v redis_data:/data --network app-network redis:7-alpine redis-server --appendonly yes --save 60 1

Write-Host ""
Write-Host "[3/5] Building API image..." -ForegroundColor Yellow
Set-Location "$ProjectDir\api"
podman build -f Containerfile -t api:latest .

Write-Host ""
Write-Host "[4/5] Building Celery Worker image..." -ForegroundColor Yellow
Set-Location "$ProjectDir\celery_worker"
podman build -f Containerfile -t celery-worker:latest .

Write-Host ""
Write-Host "[5/5] Building Nginx Proxy image..." -ForegroundColor Yellow
Set-Location "$ProjectDir\nginx"
podman build -f Containerfile -t nginx-proxy:latest .

Write-Host ""
Write-Host "=== Starting containers ===" -ForegroundColor Green

podman run -d --name api -p 8000:8000 -e REDIS_HOST=redis -e REDIS_PORT=6379 -e REDIS_DB=0 -e GUNICORN_WORKERS=4 -e DB_TYPE=sqlite -v api_data:/app/data --network app-network api:latest

Write-Host "Waiting for API to be healthy..." -ForegroundColor Yellow
for ($i = 1; $i -le 30; $i++) {
    try {
        $response = Invoke-RestMethod -Uri "http://localhost:8000/health" -Method Get -ErrorAction Stop
        if ($response.status -eq "healthy") { break }
    } catch {}
    Start-Sleep -Seconds 1
}

podman run -d --name celery-worker -e REDIS_HOST=redis -e REDIS_PORT=6379 -e REDIS_DB=1 --network app-network celery-worker:latest
podman run -d --name celery-worker-heavy -e REDIS_HOST=redis -e REDIS_PORT=6379 -e REDIS_DB=1 --network app-network celery-worker:latest celery -A celery_app.celery_app worker --loglevel=info --concurrency=2 -Q heavy,batch
podman run -d --name nginx -p 80:80 --network app-network nginx-proxy:latest

Write-Host ""
Write-Host "=== Setup Complete! ===" -ForegroundColor Green
Write-Host ""
Write-Host "Services running at:" -ForegroundColor Cyan
Write-Host "  - Nginx Proxy:    http://localhost:80"
Write-Host "  - API:            http://localhost:8000"
Write-Host "  - Redis:          localhost:6379"
Write-Host ""
Write-Host "API Documentation:" -ForegroundColor Cyan
Write-Host "  - Swagger UI:     http://localhost:8000/docs"
Write-Host "  - OpenAPI JSON:   http://localhost:8000/openapi.json"
Write-Host ""
Write-Host "API Endpoints:" -ForegroundColor Cyan
Write-Host "  - v1 items:       http://localhost:8000/api/v1/items"
Write-Host "  - v2 items:       http://localhost:8000/api/v2/items"
Write-Host "  - v2 batch:       http://localhost:8000/api/v2/items/batch"
Write-Host "  - Health:         http://localhost:8000/health"
Write-Host "  - Detailed Health:http://localhost:8000/health/detailed"
Write-Host ""
Write-Host "To stop all containers:" -ForegroundColor Yellow
Write-Host "  podman stop redis api celery-worker celery-worker-heavy nginx"
Write-Host ""
Write-Host "To remove all containers:" -ForegroundColor Yellow
Write-Host "  podman rm redis api celery-worker celery-worker-heavy nginx"

Set-Location $PSScriptRoot

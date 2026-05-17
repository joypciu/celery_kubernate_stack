#!/usr/bin/env bash
# Cleanup script for Multi-Container App (Linux/Mac)

set -e

echo "=== Stopping and removing containers ==="
podman stop redis api celery-worker celery-worker-heavy nginx 2>/dev/null || true
podman rm redis api celery-worker celery-worker-heavy nginx 2>/dev/null || true

echo ""
echo "=== Cleaning up networks ==="
podman network rm app-network 2>/dev/null || true

echo ""
echo "=== Cleaning up volumes ==="
podman volume rm redis_data api_data 2>/dev/null || true

echo ""
echo "=== Cleanup complete ==="
echo "To rebuild from scratch, run: ./setup.sh"

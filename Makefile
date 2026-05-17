.PHONY: up down clean rebuild test logs shell help

help:
	@echo "Available commands:"
	@echo "  make up       - Start all containers"
	@echo "  make down     - Stop and remove containers"
	@echo "  make clean    - Remove containers, images, and volumes"
	@echo "  make rebuild  - Rebuild images and restart containers"
	@echo "  make test     - Run Python test suite"
	@echo "  make logs     - Follow API logs"
	@echo "  make shell    - Open shell in API container"
	@echo "  make health   - Check system health"

up:
	cd podman && if [ -f setup.sh ]; then bash setup.sh; else ./setup.ps1; fi

down:
	podman stop redis api celery-worker celery-worker-heavy nginx 2>/dev/null || true
	podman rm redis api celery-worker celery-worker-heavy nginx 2>/dev/null || true

clean: down
	podman rmi api:latest celery-worker:latest nginx-proxy:latest 2>/dev/null || true
	podman volume rm redis_data api_data 2>/dev/null || true

rebuild: clean up

test:
	cd api && python -m pytest tests/ -v

logs:
	podman logs -f api

shell:
	podman exec -it api sh

health:
	curl -s http://localhost:8000/health/detailed | python -m json.tool

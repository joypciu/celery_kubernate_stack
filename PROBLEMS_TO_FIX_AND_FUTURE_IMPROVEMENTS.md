# Problems to Fix & Future Improvements

## Current Problems (Known Issues)

### 1. Celery Task Name Mismatch
- **Problem**: API sends tasks with `app.tasks.*` prefix (e.g., `app.tasks.process_new_item`), but the worker module is named `tasks`, so Celery registers them as `tasks.*`.
- **Impact**: Tasks may not be found by workers if the naming doesn't match. Currently works because `send_task` routes by name string, but explicit task names would be safer.
- **Fix**: Add explicit `name="app.tasks.*"` to each `@celery_app.task()` decorator in `celery_worker/tasks.py`.

### 2. Alembic Async Migration Incompatibility
- **Problem**: `alembic/env.py` uses a sync `engine_from_config` with an async SQLAlchemy URL (`sqlite+aiosqlite://`). Alembic's default migration runner is synchronous.
- **Impact**: Running `alembic upgrade head` will fail with async drivers.
- **Fix**: Use `alembic` with sync driver for migrations (`sqlite:///`) while keeping async driver for runtime (`sqlite+aiosqlite://`). Or use `alembic-async` extension.

### 3. CI Workflow Missing pytest-asyncio
- **Problem**: `.github/workflows/ci.yml` installs `requirements.txt` but doesn't install `pytest-asyncio`, which is required for `@pytest.mark.asyncio` tests.
- **Impact**: CI tests will fail with "unknown marker" error.
- **Fix**: Add `pip install pytest pytest-asyncio httpx` to the CI test job.

### 4. Test Suite Depends on Real Redis
- **Problem**: `tests/conftest.py` creates a test SQLite database but doesn't mock Redis. Tests that hit cache will fail if Redis isn't running.
- **Impact**: Tests aren't fully isolated. CI without Redis will fail.
- **Fix**: Mock `redis_client` in conftest.py using `unittest.mock.patch` or `fakeredis`.

### 5. Missing NetworkPolicy for Nginx
- **Problem**: `kubernetes/network-policies.yaml` defines policies for api, redis, and celery workers, but not for nginx.
- **Impact**: Nginx pod has unrestricted network access in the namespace.
- **Fix**: Add NetworkPolicy allowing nginx ingress from outside and egress only to api:8000.

### 6. Missing PDB for celery-worker-heavy
- **Problem**: `kubernetes/pod-disruption-budgets.yaml` covers api, redis, and celery-worker, but not celery-worker-heavy.
- **Impact**: Heavy worker pods can be evicted during cluster maintenance.
- **Fix**: Add PDB for `celery-worker-heavy` with `minAvailable: 1`.

### 7. No Graceful Shutdown for Celery Workers
- **Problem**: Celery workers don't have a pre-shutdown hook to finish in-flight tasks.
- **Impact**: Tasks may be lost during pod termination.
- **Fix**: Add `--warm shutdown` flag and configure K8s `terminationGracePeriodSeconds: 60`.

### 8. SQLite Write Lock Under Concurrent Access
- **Problem**: SQLite doesn't handle concurrent writes well. With 4 Gunicorn workers, simultaneous writes can cause "database is locked" errors.
- **Impact**: Occasional 500 errors under load.
- **Fix**: Add `?check_same_thread=False&timeout=30` to SQLite URL, or switch to PostgreSQL for production.

---

## Future Improvements

### Security
- [ ] Add TLS/HTTPS termination in Nginx with Let's Encrypt
- [ ] Add authentication (JWT/OAuth2) to API endpoints
- [ ] Use Kubernetes Secrets for sensitive env vars (DB passwords, API keys)
- [ ] Add Pod Security Standards (restricted) to K8s manifests
- [ ] Implement request body size limits per endpoint
- [ ] Add CSRF protection for state-changing endpoints

### Observability
- [ ] Add Prometheus metrics endpoint (`/metrics`)
- [ ] Add distributed tracing with OpenTelemetry
- [ ] Add structured log aggregation (ELK/Loki stack)
- [ ] Add Grafana dashboards for API, Celery, Redis metrics
- [ ] Add alerting rules for error rates, latency, queue depth

### Reliability
- [ ] Add circuit breaker pattern for Redis dependency
- [ ] Implement retry with exponential backoff for DB operations
- [ ] Add health check for Celery queue depth
- [ ] Implement dead letter queue for failed Celery tasks
- [ ] Add graceful shutdown handlers for all services

### Performance
- [ ] Add Redis connection pooling with `redis.ConnectionPool`
- [ ] Implement response compression (gzip/brotli) in Nginx
- [ ] Add HTTP/2 support in Nginx
- [ ] Implement request-level caching with ETag/Last-Modified
- [ ] Add database connection pool tuning for PostgreSQL

### Developer Experience
- [ ] Add `docker-compose.yml` for Docker users alongside Podman
- [ ] Add pre-commit hooks (black, ruff, mypy)
- [ ] Add API client SDK generation (OpenAPI codegen)
- [ ] Add local development hot-reload with `uvicorn --reload`
- [ ] Add seed data script for quick demo setup
- [ ] Add Postman collection / Insomnia workspace export

### Infrastructure
- [ ] Add Helm chart for Kubernetes deployment
- [ ] Add Terraform module for cloud infrastructure
- [ ] Add HorizontalPodAutoscaler (HPA) for API and workers
- [ ] Add Redis Sentinel or Redis Cluster for HA
- [ ] Add PostgreSQL StatefulSet with persistent storage
- [ ] Add ArgoCD/GitOps deployment pipeline

### Testing
- [ ] Add integration tests with real Redis (testcontainers)
- [ ] Add load testing with k6 or locust
- [ ] Add contract tests for API versioning
- [ ] Add mutation testing to verify test quality
- [ ] Add E2E tests for full request flow through Nginx -> API -> DB

### Features
- [ ] Add WebSocket support for real-time task status updates
- [ ] Add file upload/download endpoints with S3 storage
- [ ] Add rate limiting per API key/user (not just IP)
- [ ] Add export/import endpoints (CSV, JSON)
- [ ] Add soft delete with restore capability
- [ ] Add audit log for all CRUD operations

---

## Beginner-Friendly Improvements (Done)
- [x] Comprehensive README with architecture diagram and glossary
- [x] Step-by-step setup guide for complete beginners
- [x] Inline code comments and docstrings in all Python files
- [x] CONTRIBUTING.md with first-time contributor guide
- [x] Clear explanation of "why" behind each technology choice
- [x] Troubleshooting section for common errors

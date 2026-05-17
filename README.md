# Multi-Container FastAPI + Celery + Kubernetes Project

> A production-pattern project where every technology solves a specific real problem. Built for learning and ready for production.

---

## Table of Contents
- [What This Project Does](#what-this-project-does)
- [Who This Is For](#who-this-is-for)
- [Quick Start (5 minutes)](#quick-start-5-minutes)
- [Architecture Diagram](#architecture-diagram)
- [Technology Glossary (What Each Thing Does)](#technology-glossary-what-each-thing-does)
- [How a Request Flows Through the System](#how-a-request-flows-through-the-system)
- [Project Structure](#project-structure)
- [Detailed Setup Guide](#detailed-setup-guide)
- [API Endpoints](#api-endpoints)
- [Testing](#testing)
- [Kubernetes Deployment](#kubernetes-deployment)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)

---

## What This Project Does

This is a **complete API system** that lets you create, read, update, and delete items. But it's not just a simple CRUD app - it's built like a real production system with:

- **Background task processing** (heavy work happens in the background, not blocking the API)
- **Caching** (frequent reads are served from memory, not the database)
- **Rate limiting** (prevents abuse and protects the system)
- **API versioning** (v1 and v2 coexist, so old clients don't break)
- **Health checks** (know when something is wrong before users do)
- **Kubernetes ready** (can run on a single laptop or scale to hundreds of servers)

---

## Who This Is For

- **Beginners** who want to understand how real systems are built
- **Students** learning about containers, orchestration, and microservices
- **Developers** who want a template for their own FastAPI projects
- **Anyone** who wants to see how Redis, Celery, Nginx, and Kubernetes work together

No prior experience with these tools is required. Each section explains the "why" before the "how."

---

## Quick Start (5 minutes)

### Prerequisites
- **Podman** installed ([installation guide](https://podman.io/getting-started/installation))
- **PowerShell** (Windows) or **bash** (Linux/Mac)

### One Command to Start Everything

```powershell
cd podman
.\setup.ps1
```

Or on Linux/Mac:

```bash
cd podman
./setup.sh
```

That's it. This will:
1. Create a network for containers to talk to each other
2. Build the API, Celery worker, and Nginx images
3. Start all 5 containers (Redis, API, 2 Celery workers, Nginx)

### Verify It Works

```powershell
.\test-crud.ps1
```

You should see **22 passed, 0 failed**.

### Access the Services

| Service | URL | What You'll See |
|---------|-----|-----------------|
| API | http://localhost:8000 | `{"status": "healthy", "versions": ["v1", "v2"]}` |
| Swagger UI | http://localhost:8000/docs | Interactive API documentation |
| Nginx Proxy | http://localhost:8000 | Same as API (proxied through Nginx) |
| Detailed Health | http://localhost:8000/health/detailed | DB, Redis, and Celery status |

### Stop Everything

```powershell
.\cleanup.ps1
```

---

## Architecture Diagram

```
                    ┌─────────────────────────────────────────────┐
                    │                 YOUR BROWSER                │
                    │           (or curl, Postman, etc.)          │
                    └─────────────────────┬───────────────────────┘
                                          │
                                          │ HTTP Request
                                          ▼
                    ┌─────────────────────────────────────────────┐
                    │              NGINX (Port 80)                │
                    │  ┌───────────────────────────────────────┐  │
                    │  │  Rate Limiter: Blocks abusive clients  │  │
                    │  │  Reverse Proxy: Forwards to API        │  │
                    │  │  Max 10 requests/second per IP         │  │
                    │  └───────────────────────────────────────┘  │
                    └─────────────────────┬───────────────────────┘
                                          │
                                          │ Internal network only
                                          ▼
                    ┌─────────────────────────────────────────────┐
                    │              API (Port 8000)                │
                    │  ┌───────────────────────────────────────┐  │
                    │  │  Gunicorn (4 worker processes)        │  │
                    │  │  ┌───┐ ┌───┐ ┌───┐ ┌───┐             │  │
                    │  │  │P1 │ │P2 │ │P3 │ │P4 │  ← Each is  │  │
                    │  │  └───┘ └───┘ └───┘ └───┘    a separate│  │
                    │  │                              Python    │  │
                    │  │  Uvicorn (async event loop in each)   │  │
                    │  │  process with its own GIL              │  │
                    │  └───────────────────────────────────────┘  │
                    │                                             │
                    │  Routes:                                    │
                    │  /api/v1/items  → v1 endpoints              │
                    │  /api/v2/items  → v2 endpoints (new fields) │
                    │  /health        → Health check              │
                    └────┬──────────────────────┬────────────────┘
                         │                      │
              ┌──────────▼──────┐    ┌──────────▼──────────────┐
              │   SQLite / DB   │    │      Redis (Port 6379)  │
              │  ┌───────────┐  │    │  ┌───────────────────┐  │
              │  │ items.db  │  │    │  │ Cache: GET results│  │
              │  │ Persistent│  │    │  │ Broker: Celery    │  │
              │  │ storage   │  │    │  │ messages          │  │
              │  └───────────┘  │    │  └───────────────────┘  │
              └─────────────────┘    └──────────┬──────────────┘
                                                │
                                   ┌────────────▼──────────────┐
                                   │   Celery Workers          │
                                   │  ┌─────────────────────┐  │
                                   │  │ Default Worker (x4) │  │
                                   │  │ Handles: CRUD tasks │  │
                                   │  └─────────────────────┘  │
                                   │  ┌─────────────────────┐  │
                                   │  │ Heavy Worker (x2)   │  │
                                   │  │ Handles: heavy/batch│  │
                                   │  └─────────────────────┘  │
                                   └───────────────────────────┘
```

---

## Technology Glossary (What Each Thing Does)

| Technology | Simple Explanation | Real-World Analogy |
|---|---|---|
| **FastAPI** | Python web framework for building APIs | A restaurant's order-taking counter |
| **Gunicorn** | Process manager that runs multiple copies of your app | A restaurant manager who hires multiple cashiers |
| **Uvicorn** | Async server that handles many connections at once | A cashier who can take multiple orders simultaneously |
| **SQLite** | File-based database, no server needed | A notebook where you write down orders |
| **Redis** | In-memory data store (fast!) | A whiteboard for quick notes and reminders |
| **Celery** | Background task processor | Kitchen staff who cook orders in the background |
| **Nginx** | Reverse proxy and rate limiter | A bouncer who controls who enters and how fast |
| **Podman** | Container runtime (like Docker, but no daemon) | A shipping container for your app |
| **Kubernetes** | Container orchestrator (manages many containers) | A port manager who coordinates hundreds of shipping containers |
| **Alembic** | Database migration tool | A version control system for your database schema |

### Why Each Technology Exists

| Technology | Problem It Solves | What Happens Without It |
|---|---|---|
| **Gunicorn + Uvicorn** | Single process = one request at a time. Gunicorn spawns separate OS processes, each with its own Python interpreter and GIL. | Requests queue up under load. No parallelism. The GIL blocks all concurrent execution. |
| **SQLite (primary)** | Zero-config, file-based database. No separate DB server needed for development and small deployments. | Need to install and manage PostgreSQL just to test. Slower local dev cycle. |
| **PostgreSQL (ready)** | Production-grade DB. Switch by setting `DB_TYPE=postgres` and a connection string. Zero code changes. | Rewrite all queries when scaling. Lock-in to one database. |
| **Redis Caching** | Repeated GET requests re-compute every time. Redis stores results in memory for sub-millisecond reads. | Every request hits the database. Response times stay high even for unchanged data. |
| **Celery Workers** | Heavy operations (data processing, reports) take seconds. Users shouldn't wait. Celery runs them in the background. | API blocks for seconds per request. Timeouts. Poor user experience. |
| **Separate Heavy Queue** | A slow task blocks all other tasks in one queue. Quick tasks get stuck behind heavy ones. | Notifications wait minutes behind a 30-second job. |
| **Nginx Rate Limiting** | A misbehaving client or DDoS can overwhelm your API and crash it. | Backend gets flooded. All users affected. No defense layer. |
| **Nginx Reverse Proxy** | Exposing internal ports directly is insecure. One entry point with centralized control. | No centralized access control, logging, or TLS termination. |
| **API Versioning** | APIs evolve but existing clients can't break. Add features without breaking old integrations. | Force all clients to update at once. Breaking changes cause outages. |
| **Kubernetes** | Running 6+ containers manually is error-prone. Need health checks, restart policies, resource limits, scaling. | Containers die silently. No auto-restart. Resource starvation. Manual recovery. |

---

## How a Request Flows Through the System

Let's trace what happens when you create an item:

```
1. You send: POST http://localhost/api/v2/items {"name": "My Item"}

2. Nginx receives the request
   - Checks rate limit (have you sent too many requests?)
   - If OK, forwards to the API

3. API (Gunicorn) receives the request
   - Gunicorn picks one of its 4 worker processes
   - That worker's Uvicorn event loop handles the request

4. The v2 router processes the request
   - Validates the input (does it have a name?)
   - Calls storage.create_item()

5. Storage layer
   - Generates a unique ID (UUID)
   - Saves to SQLite database
   - Caches the result in Redis (so future reads are fast)
   - Sends a Celery task to process the item in the background

6. Response sent back to you
   - Returns the created item with 201 status
   - You don't wait for the background task!

7. Celery worker (separate process) picks up the task
   - Processes the item (simulated work)
   - Stores the result in Redis
   - You can check the status later with GET /api/v2/tasks/{task_id}
```

---

## Project Structure

```
multi-container-projects-using-celery-kubernates/
│
├── README.md                              ← You are here!
├── PROBLEMS_TO_FIX_AND_FUTURE_IMPROVEMENTS.md ← Known issues and roadmap
├── CONTRIBUTING.md                        ← How to contribute
├── Makefile                               ← Shortcuts for common commands
├── .env.example                           ← Environment variables template
├── .gitignore                             ← Files git should ignore
│
├── api/                                   ← The main API application
│   ├── app/
│   │   ├── main.py                        ← FastAPI app entry point
│   │   ├── database.py                    ← Database connection (SQLite/PostgreSQL)
│   │   ├── models.py                      ← Database table definitions
│   │   ├── storage.py                     ← CRUD operations + Redis caching
│   │   ├── celery_app.py                  ← Celery configuration
│   │   ├── integration_check.py           ← Startup health checks
│   │   ├── schemas_v1.py                  ← v1 request/response models
│   │   ├── schemas_v2.py                  ← v2 models (adds category, priority)
│   │   └── routers/
│   │       ├── v1.py                      ← v1 API endpoints
│   │       └── v2.py                      ← v2 API endpoints (new features)
│   ├── tests/
│   │   ├── conftest.py                    ← Test configuration and fixtures
│   │   └── test_api.py                    ← API tests
│   ├── alembic/                           ← Database migrations
│   ├── Containerfile                      ← How to build the API image
│   ├── requirements.txt                   ← Python dependencies
│   ├── startup.sh                         ← Runs on container start
│   └── .containerignore                   ← Files to exclude from image
│
├── celery_worker/                         ← Background task workers
│   ├── celery_app.py                      ← Celery configuration (same as API)
│   ├── tasks.py                           ← Background task definitions
│   ├── Containerfile                      ← How to build the worker image
│   ├── requirements.txt                   ← Python dependencies
│   └── .containerignore                   ← Files to exclude from image
│
├── nginx/                                 ← Reverse proxy
│   ├── nginx.conf                         ← Nginx config for local/Podman
│   ├── nginx-k8s.conf                     ← Nginx config for Kubernetes
│   ├── Containerfile                      ← How to build the Nginx image
│   └── .containerignore                   ← Files to exclude from image
│
├── kubernetes/                            ← Kubernetes deployment files
│   ├── namespace.yaml                     ← Creates the app namespace
│   ├── api-deployment.yaml                ← API deployment + service + PVC
│   ├── redis-deployment.yaml              ← Redis deployment + service
│   ├── celery-worker-deployment.yaml      ← Celery workers deployment
│   ├── nginx-deployment.yaml              ← Nginx deployment + service
│   ├── network-policies.yaml              ← Pod-to-pod traffic rules
│   ├── pod-disruption-budgets.yaml        ← Availability during maintenance
│   └── podman-kube.yaml                   ← Single pod for podman play kube
│
└── podman/                                ← Podman setup and scripts
    ├── podman-compose.yaml                ← Container orchestration file
    ├── setup.ps1                          ← One-command setup script
    ├── cleanup.ps1                        ← Stop and remove everything
    ├── test-crud.ps1                      ← Automated test suite
    ├── kube-deploy.ps1                    ← Deploy to Kubernetes
    └── kube-cleanup.ps1                   ← Clean up Kubernetes
```

---

## Detailed Setup Guide

### Step 1: Install Podman

**Windows:**
1. Download Podman Desktop from https://podman-desktop.io/
2. Run the installer
3. Open PowerShell and verify: `podman --version`

**Linux:**
```bash
# Ubuntu/Debian
sudo apt install podman

# Fedora
sudo dnf install podman
```

**Mac:**
```bash
brew install podman
podman machine init
podman machine start
```

### Step 2: Clone or Download the Project

If you have the project already, skip this step.

### Step 3: Understand the Containers

Before running anything, know what will start:

| Container | Purpose | Port |
|-----------|---------|------|
| `redis` | Cache + message broker | 6379 |
| `api` | FastAPI application | 8000 |
| `celery-worker` | Background tasks (default queue) | none |
| `celery-worker-heavy` | Background tasks (heavy/batch queue) | none |
| `nginx` | Reverse proxy + rate limiter | 80 |

### Step 4: Start the Project

```powershell
cd "path/to/podman"
.\setup.ps1
```

**What this does:**
1. Creates a Podman network called `app-network` (containers use this to talk to each other)
2. Starts Redis with persistence enabled (data survives restarts)
3. Builds the API image from `api/Containerfile`
4. Builds the Celery worker image from `celery_worker/Containerfile`
5. Builds the Nginx image from `nginx/Containerfile`
6. Starts all containers in the correct order

### Step 5: Verify Everything Works

```powershell
.\test-crud.ps1
```

This runs 22 tests covering:
- Health checks (API and Nginx)
- Create, Read, Update, Delete operations (v1 and v2)
- Filtering by category and priority
- Pagination
- Background task processing
- Batch creation
- Nginx proxy routing
- Rate limiting

### Step 6: Explore the API

Open your browser to http://localhost:8000/docs to see the interactive API documentation.

Try these commands in PowerShell:

```powershell
# Create an item
Invoke-RestMethod -Uri "http://localhost/api/v2/items" -Method POST -Body '{"name":"Test","category":"demo","priority":5}' -ContentType "application/json"

# List all items
Invoke-RestMethod -Uri "http://localhost/api/v2/items"

# Check health
Invoke-RestMethod -Uri "http://localhost/health"
```

### Step 7: Stop Everything

```powershell
.\cleanup.ps1
```

---

## API Endpoints

### Health Checks

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Basic health check |
| GET | `/health/detailed` | Checks database, Redis, and Celery |

### Version 1 (Basic CRUD)

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/items` | Create item (name, description) |
| GET | `/api/v1/items` | List all items |
| GET | `/api/v1/items/{id}` | Get single item |
| PUT | `/api/v1/items/{id}` | Update item |
| DELETE | `/api/v1/items/{id}` | Delete item |

### Version 2 (Enhanced)

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v2/items` | Create item (name, description, **category**, **priority**) |
| GET | `/api/v2/items` | List items (filter by category/priority, pagination) |
| GET | `/api/v2/items/{id}` | Get single item |
| PUT | `/api/v2/items/{id}` | Update item |
| DELETE | `/api/v2/items/{id}` | Delete item |
| POST | `/api/v2/items/batch` | Create multiple items at once |
| POST | `/api/v2/items/{id}/process` | Trigger background processing |
| GET | `/api/v2/tasks/{task_id}` | Check background task status |

### Query Parameters (v2 list)

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `skip` | int | 0 | Number of items to skip (for pagination) |
| `limit` | int | 50 | Max items to return (max 100) |
| `category` | string | null | Filter by category |
| `priority` | int | null | Filter by priority |

---

## Testing

### Run the Full Test Suite

```powershell
cd podman
.\test-crud.ps1
```

### Run Python Unit Tests

```powershell
cd api
pip install -r requirements.txt
pip install pytest pytest-asyncio httpx
python -m pytest tests/ -v
```

### What the Tests Check

1. **Health checks** - API and Nginx respond correctly
2. **CRUD operations** - Create, read, update, delete work in both v1 and v2
3. **Filtering** - Category and priority filters return correct results
4. **Pagination** - `skip` and `limit` parameters work
5. **Background tasks** - Celery processes tasks asynchronously
6. **Batch operations** - Multiple items created at once
7. **Proxy routing** - Nginx correctly forwards to the API
8. **Rate limiting** - Too many requests get blocked (429 status)

---

## Kubernetes Deployment

### Prerequisites
- A running Kubernetes cluster (minikube, kind, or cloud provider)
- Podman or Docker for building images

### Deploy

```powershell
cd podman
.\kube-deploy.ps1
```

**What this does:**
1. Builds container images
2. Creates the `multi-container-app` namespace
3. Deploys Redis, API, Celery workers, and Nginx
4. Applies network policies and pod disruption budgets

### Verify

```powershell
kubectl get all -n multi-container-app
```

### Clean Up

```powershell
.\kube-cleanup.ps1
```

### Kubernetes Features Included

| Feature | File | Purpose |
|---------|------|---------|
| Namespace | `namespace.yaml` | Isolates the app from other workloads |
| Deployments | `*-deployment.yaml` | Manages container replicas and updates |
| Services | Inside deployment files | Network access to pods |
| PVC | `api-deployment.yaml` | Persistent storage for SQLite |
| Network Policies | `network-policies.yaml` | Controls pod-to-pod traffic |
| PDBs | `pod-disruption-budgets.yaml` | Ensures availability during maintenance |
| Health Probes | `api-deployment.yaml` | Automatic restart on failure |
| Resource Limits | `*-deployment.yaml` | Prevents resource starvation |

---

## Troubleshooting

### Container Won't Start

```powershell
# Check container logs
podman logs <container-name>

# Check container status
podman ps -a

# View all container events
podman events
```

### API Not Responding

```powershell
# Check if API is healthy
podman exec api curl -f http://localhost:8000/health

# Check API logs
podman logs api

# Restart the API container
podman restart api
```

### Redis Connection Issues

```powershell
# Check if Redis is running
podman exec redis redis-cli ping
# Should return: PONG

# Check Redis logs
podman logs redis
```

### Celery Tasks Not Processing

```powershell
# Check worker logs
podman logs celery-worker
podman logs celery-worker-heavy

# Check Redis queues
podman exec redis redis-cli llen celery
```

### Nginx Proxy Errors

```powershell
# Check Nginx config syntax
podman exec nginx nginx -t

# Check Nginx logs
podman logs nginx

# Reload Nginx config
podman exec nginx nginx -s reload
```

### "Port Already in Use" Error

```powershell
# Find what's using the port
netstat -ano | findstr :8000
netstat -ano | findstr :80

# Kill the process (replace PID with the actual process ID)
taskkill /PID <PID> /F
```

### Database Issues

```powershell
# Check SQLite file exists
podman exec api ls -la /app/data/

# Reset the database (WARNING: deletes all data)
podman volume rm podman_api_data
```

### Clean Slate

If everything is broken and you want to start fresh:

```powershell
.\cleanup.ps1

# Remove all volumes
podman volume prune -f

# Remove all networks
podman network prune -f

# Remove all images
podman image prune -a -f

# Start again
.\setup.ps1
```

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for a detailed guide on how to contribute to this project.

### Quick Contribution Steps

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/my-feature`)
3. Make your changes
4. Run tests (`.\test-crud.ps1`)
5. Commit your changes (`git commit -m "Add my feature"`)
6. Push to your fork (`git push origin feature/my-feature`)
7. Open a Pull Request

---

## License

MIT

---

## Need Help?

- Check the [Troubleshooting](#troubleshooting) section
- Read [PROBLEMS_TO_FIX_AND_FUTURE_IMPROVEMENTS.md](PROBLEMS_TO_FIX_AND_FUTURE_IMPROVEMENTS.md) for known issues
- Open an issue on GitHub

# Podman Guide

Complete guide for using this project with Podman on any machine.

---

## Table of Contents

1. [What is Podman](#what-is-podman)
2. [Install Podman](#install-podman)
3. [Podman vs Docker](#podman-vs-docker)
4. [First-Time Setup](#first-time-setup)
5. [Running This Project](#running-this-project)
6. [Managing Containers](#managing-containers)
7. [Using Podman Compose](#using-podman-compose)
8. [Using Podman Kube Play](#using-podman-kube-play)
9. [Moving to Another Machine](#moving-to-another-machine)
10. [Podman Desktop](#podman-desktop)
11. [Troubleshooting](#troubleshooting)
12. [Common Commands Reference](#common-commands-reference)

---

## What is Podman

Podman is a container engine that is compatible with Docker but has key differences:

- **Daemonless**: No background daemon running as root. Each container is a child process of the user who started it.
- **Rootless**: Containers run as your user by default. No sudo needed.
- **Kubernetes-native**: Understands Kubernetes YAML manifests natively via `podman kube play`.
- **Drop-in replacement**: `alias docker=podman` works for most commands.

## Install Podman

### Windows

1. Download from https://podman.io/docs/installation
2. Or install via winget:
   ```powershell
   winget install RedHat.Podman
   ```
3. Initialize the VM:
   ```powershell
   podman machine init
   podman machine start
   ```

### Linux (Ubuntu/Debian)

```bash
sudo apt update
sudo apt install -y podman
```

### macOS

```bash
brew install podman
podman machine init
podman machine start
```

### Verify Installation

```bash
podman --version
podman info
```

## Podman vs Docker

| Feature | Docker | Podman |
|---|---|---|
| Daemon | Required (runs as root) | Not needed (daemonless) |
| Root access | Required for daemon | Not required (rootless by default) |
| Kubernetes YAML | No native support | `podman kube play` |
| Systemd integration | Manual | Native |
| Security | Daemon is a single point of failure | Each container is isolated |
| Compose files | `docker compose` | `podman-compose` |
| Image compatibility | OCI format | OCI format (same images work) |

**Can you use Docker images with Podman?** Yes. Podman pulls from the same registries (Docker Hub, Quay, etc.) and runs the same images.

**Can you alias Docker to Podman?** Yes:
```bash
alias docker=podman
alias docker-compose="podman-compose"
```

## First-Time Setup

### Windows

```powershell
# Check if machine exists
podman machine list

# If no machine or it's stopped, start it
podman machine start

# Verify
podman ps
```

### Fix DNS Issues (Windows WSL)

If you get "Temporary failure in name resolution":

```powershell
podman machine ssh podman-machine-default "sudo sh -c 'echo nameserver 8.8.8.8 > /etc/resolv.conf && echo nameserver 8.8.4.4 >> /etc/resolv.conf'"
```

## Running This Project

### Method 1: Setup Script (Recommended)

```powershell
cd "path\to\project\podman"
.\setup.ps1
```

This does everything:
1. Creates Podman network
2. Pulls Redis image
3. Builds API, Celery, and Nginx images
4. Starts all 5 containers
5. Waits for API to be healthy before starting Nginx

### Method 2: Podman Compose

```powershell
cd "path\to\project\podman"
podman-compose up -d
```

### Method 3: Manual Commands

```powershell
# Create network
podman network create app-network

# Start Redis
podman run -d --name redis -p 6379:6379 -v redis_data:/data --network app-network redis:7-alpine

# Build images
cd path\to\project\api
podman build -f Containerfile -t api:latest .

cd path\to\project\celery_worker
podman build -f Containerfile -t celery-worker:latest .

cd path\to\project\nginx
podman build -f Containerfile -t nginx-proxy:latest .

# Start containers
podman run -d --name api -p 8000:8000 -e REDIS_HOST=redis -e REDIS_PORT=6379 -e DB_TYPE=sqlite -v api_data:/app/data --network app-network api:latest

# Wait for API to start, then:
podman run -d --name celery-worker -e REDIS_HOST=redis -e REDIS_PORT=6379 -e REDIS_DB=1 --network app-network celery-worker:latest
podman run -d --name celery-worker-heavy -e REDIS_HOST=redis -e REDIS_PORT=6379 -e REDIS_DB=1 --network app-network celery-worker:latest celery -A celery_app.celery_app worker --loglevel=info --concurrency=2 -Q heavy,batch
podman run -d --name nginx -p 80:80 --network app-network nginx-proxy:latest
```

## Managing Containers

### View Running Containers

```powershell
podman ps
podman ps -a          # Include stopped
podman ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
```

### View Logs

```powershell
podman logs api
podman logs celery-worker
podman logs nginx
podman logs -f api    # Follow (like tail -f)
podman logs --tail 50 api   # Last 50 lines
```

### Restart

```powershell
podman restart api
podman restart nginx
```

### Stop All

```powershell
podman stop redis api celery-worker celery-worker-heavy nginx
```

### Remove All

```powershell
.\cleanup.ps1
```

Or manually:
```powershell
podman stop redis api celery-worker celery-worker-heavy nginx
podman rm redis api celery-worker celery-worker-heavy nginx
podman rmi api celery-worker nginx-proxy
podman volume rm redis_data api_data
```

### Rebuild After Code Changes

```powershell
# Stop and remove old containers
podman stop api celery-worker celery-worker-heavy nginx
podman rm api celery-worker celery-worker-heavy nginx
podman rmi api celery-worker nginx-proxy

# Rebuild
cd path\to\project\api
podman build -f Containerfile -t api:latest .

cd path\to\project\celery_worker
podman build -f Containerfile -t celery-worker:latest .

cd path\to\project\nginx
podman build -f Containerfile -t nginx-proxy:latest .

# Restart
cd path\to\project\podman
.\setup.ps1
```

## Using Podman Compose

Podman Compose reads the same `docker-compose.yaml` format.

```powershell
# Install podman-compose
pip install podman-compose

# Start
cd podman
podman-compose up -d

# View logs
podman-compose logs -f api

# Stop
podman-compose down

# Rebuild and restart
podman-compose up -d --build
```

## Using Podman Kube Play

Podman can run Kubernetes YAML manifests directly, without a cluster.

### Deploy

```powershell
cd podman
.\kube-deploy.ps1
```

Or manually:
```powershell
# Build images
podman build -f ../api/Containerfile -t localhost/api:latest ../api/
podman build -f ../celery_worker/Containerfile -t localhost/celery-worker:latest ../celery_worker/
podman build -f ../nginx/Containerfile -t localhost/nginx-proxy:latest ../nginx/

# Deploy
podman kube play ../kubernetes/podman-kube.yaml
```

### View

```powershell
podman pod ps
podman ps
```

### Remove

```powershell
.\kube-cleanup.ps1
```

Or:
```powershell
podman kube down ../kubernetes/podman-kube.yaml
```

## Moving to Another Machine

### Option A: Copy Source + Rebuild (Recommended)

1. Copy the entire project folder to the new machine
2. Install Podman on the new machine
3. Run `.\setup.ps1`

The project builds everything from source. No pre-built images needed.

### Option B: Export/Import Images

On the source machine:
```powershell
# Save images to files
podman save -o api-image.tar localhost/api:latest
podman save -o celery-image.tar localhost/celery-worker:latest
podman save -o nginx-image.tar localhost/nginx-proxy:latest
```

Transfer the `.tar` files to the new machine, then:
```powershell
# Load images
podman load -i api-image.tar
podman load -i celery-image.tar
podman load -i nginx-image.tar

# Start containers (skip build step)
podman run -d --name redis -p 6379:6379 -v redis_data:/data --network app-network redis:7-alpine
podman run -d --name api -p 8000:8000 -e REDIS_HOST=redis -e REDIS_PORT=6379 -e DB_TYPE=sqlite -v api_data:/app/data --network app-network localhost/api:latest
podman run -d --name celery-worker -e REDIS_HOST=redis -e REDIS_PORT=6379 -e REDIS_DB=1 --network app-network localhost/celery-worker:latest
podman run -d --name celery-worker-heavy -e REDIS_HOST=redis -e REDIS_PORT=6379 -e REDIS_DB=1 --network app-network localhost/celery-worker:latest celery -A celery_app.celery_app worker --loglevel=info --concurrency=2 -Q heavy,batch
podman run -d --name nginx -p 80:80 --network app-network localhost/nginx-proxy:latest
```

### Option C: Push to Registry

On the source machine:
```powershell
podman tag localhost/api:latest your-registry.com/api:latest
podman push your-registry.com/api:latest
```

On the new machine:
```powershell
podman pull your-registry.com/api:latest
```

### Requirements on New Machine

- Podman installed
- Same OS architecture (x86_64 or ARM64)
- Ports 80, 8000, 6379 available
- At least 2GB RAM

## Podman Desktop

Podman Desktop provides a GUI for managing containers.

1. Install from https://podman-desktop.io
2. Open Podman Desktop
3. Go to **Containers** tab to see all running containers
4. Click a container to view logs, inspect, stop, restart, or delete
5. Go to **Images** tab to see built images
6. Go to **Pods** tab for kube play deployments
7. Use the **Terminal** feature to exec into containers

## Troubleshooting

### Podman Machine Won't Start

```powershell
podman machine stop
podman machine start
```

### DNS Resolution Fails

```powershell
podman machine ssh podman-machine-default "sudo sh -c 'echo nameserver 8.8.8.8 > /etc/resolv.conf && echo nameserver 8.8.4.4 >> /etc/resolv.conf'"
```

### Port Already in Use

```powershell
# Find what's using the port
netstat -ano | findstr :80
netstat -ano | findstr :8000
netstat -ano | findstr :6379

# Kill the process
Stop-Process -Id <PID> -Force
```

### Container Won't Start

```powershell
# Check logs
podman logs api

# Check container status
podman ps -a

# Remove and recreate
podman rm api
podman run -d --name api -p 8000:8000 -e REDIS_HOST=redis --network app-network api:latest
```

### Redis Connection Issues

```powershell
podman exec -it redis redis-cli ping
# Should return: PONG
```

### Nginx 502 Bad Gateway

This means Nginx can't reach the API. Usually happens if Nginx starts before the API is ready.

```powershell
# Restart Nginx after API is healthy
podman restart nginx
```

### Disk Space Full

```powershell
# Remove unused images
podman image prune -a

# Remove unused volumes
podman volume prune

# Remove everything not running
podman system prune -a --volumes
```

### Reset Everything

```powershell
podman machine stop
podman machine reset
podman machine init
podman machine start
```

## Common Commands Reference

### Images

```powershell
podman images                     # List images
podman build -t name:tag .        # Build image
podman pull image:tag             # Pull image
podman rmi image:tag              # Remove image
podman save -o file.tar image     # Export image
podman load -i file.tar           # Import image
```

### Containers

```powershell
podman ps                         # Running containers
podman ps -a                      # All containers
podman run -d --name n image      # Run container
podman stop name                  # Stop container
podman start name                 # Start container
podman restart name               # Restart container
podman rm name                    # Remove container
podman logs name                  # View logs
podman logs -f name               # Follow logs
podman exec -it name sh           # Shell into container
podman inspect name               # Container details
```

### Networks

```powershell
podman network ls                 # List networks
podman network create name        # Create network
podman network rm name            # Remove network
podman network inspect name       # Network details
```

### Volumes

```powershell
podman volume ls                  # List volumes
podman volume create name         # Create volume
podman volume rm name             # Remove volume
podman volume inspect name        # Volume details
```

### Pods (kube play)

```powershell
podman pod ps                     # List pods
podman pod create --name n        # Create pod
podman kube play file.yaml        # Deploy from K8s YAML
podman kube down file.yaml        # Remove K8s deployment
```

### System

```powershell
podman info                       # System info
podman version                    # Podman version
podman system df                  # Disk usage
podman system prune               # Clean up unused
podman machine list               # List VMs
podman machine start              # Start VM
podman machine stop               # Stop VM
```

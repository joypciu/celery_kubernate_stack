#!/bin/sh
set -e

echo "========================================"
echo "  System Integration Check"
echo "========================================"
echo ""

python -m app.integration_check
if [ $? -ne 0 ]; then
    echo ""
    echo "WARNING: Integration checks failed. Starting anyway..."
    echo ""
fi

echo ""
echo "========================================"
echo "  Starting Gunicorn"
echo "  Workers: ${GUNICORN_WORKERS} (separate processes, no GIL sharing)"
echo "  Worker class: UvicornWorker (async, single-threaded per worker)"
echo "========================================"
echo ""

exec gunicorn app.main:app \
    -k uvicorn.workers.UvicornWorker \
    -b 0.0.0.0:${API_PORT} \
    -w ${GUNICORN_WORKERS} \
    --threads 1 \
    --log-level ${GUNICORN_LOG_LEVEL} \
    --access-logfile - \
    --error-logfile -

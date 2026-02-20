# HTTP Load Balancer

A lightweight, production-inspired HTTP load balancer built in pure Python — featuring **Least Connections** routing, **active health checks**, **multi-threaded request handling**, and **Docker support**.

---

## System Architecture

```
  Client
    │
    │  HTTP request
    ▼
┌─────────────────────────────────────────────┐
│              Load Balancer  :8000            │
│                                             │
│   1. Pick the backend with fewest active    │
│      connections  (Least Connections)       │
│                                             │
│   2. Forward request, stream response back  │
│                                             │
│   3. Health-check thread polls every 2 s   │
│      — bad backends are skipped            │
└──────────┬──────────┬──────────┬───────────┘
           │          │          │
           ▼          ▼          ▼
       Backend 1  Backend 2  Backend N
        :8001      :8002      :800N
```

### Components

| Component | File | Role |
|---|---|---|
| **Load Balancer** | `load_balancer/load_balancer.py` | Accepts inbound HTTP traffic, routes to healthy backends using least-connections, handles 503/502 gracefully |
| **Backend Server** | `backend/app/server.py` | Minimal HTTP server that responds with its name; simulates a real application node |
| **Stress Tester** | `test.py` | Orchestrates backends + LB, fires 1000 concurrent requests, reports RPS |

---

## Features

### ⚖️ Least Connections Load Balancing
Requests are always routed to the backend with the **fewest active connections** at that instant, preventing any single backend from being overwhelmed when requests have varying durations.

```python
def get_least_connection_backend():
    with lock:
        return min(healthy_backends, key=lambda b: connections[b])
```

### 🩺 Active Health Checks
A dedicated **background daemon thread** polls every backend every **2 seconds**. Any backend that fails to respond within the 1-second timeout is automatically removed from the healthy pool. It is re-added as soon as it recovers.

```python
def health_check():
    while True:
        new_healthy = set()
        for b in BACKENDS:
            try:
                requests.get(b, timeout=1)
                new_healthy.add(b)
            except:
                pass
        healthy_backends = new_healthy
        time.sleep(2)
```

### 🧵 Multi-threaded Request Handling
Uses Python's `ThreadingHTTPServer` — each incoming HTTP request spawns its own thread, enabling **true concurrent handling** of multiple in-flight requests without blocking.

### 🔒 Thread-safe Connection Tracking
A `threading.Lock` guards the `connections` dictionary and `healthy_backends` set. The connection counter is **incremented before** forwarding and **decremented in a `finally` block**, ensuring correctness even on errors or timeouts.

### 🚨 Graceful Failure Responses
| Scenario | HTTP Status | Body |
|---|---|---|
| All backends down | `503 Service Unavailable` | `No healthy backends` |
| Chosen backend times out mid-request | `502 Bad Gateway` | `Backend failed` |

### 🐳 Docker Support
Both the load balancer and backend ship with minimal `Dockerfile`s based on `python:3.11-slim`.

```bash
# Build and run a backend
docker build -t backend ./backend/app
docker run -p 8001:8001 backend 8001 Server-1

# Build and run the load balancer
docker build -t loadbalancer ./load_balancer
docker run -p 8000:8000 loadbalancer 8001 8002 8003
```

---

## Getting Started

### Prerequisites
- Python 3.11+
- `pip install requests`

### Running Locally

**1. Start backends manually:**
```bash
python backend/app/server.py 8001 Server-1
python backend/app/server.py 8002 Server-2
python backend/app/server.py 8003 Server-3
```

**2. Start the load balancer:**
```bash
python load_balancer/load_balancer.py 8001 8002 8003
```

**3. Send a request:**
```bash
curl http://localhost:8000
# Hello from Server-1  (or Server-2, Server-3 — based on least connections)
```

### Running the Automated Stress Test
```bash
python test.py
# Enter backend ports (comma separated): 8001,8002,8003
```
The script starts all backends and the load balancer automatically, fires 1000 requests, then prints results.

---

## Benchmarks

Tested locally on macOS using `test.py` (1000 total requests, 50 concurrent workers, 3 backends).

| Metric | Value |
|---|---|
| Total Requests | 1,000 |
| Concurrency (threads) | 50 |
| Backends | 3 |
| Total Time | ~1.8 – 2.2 sec |
| **Requests per Second** | **~450 – 550 RPS** |
| Error Rate | 0% (all backends healthy) |

> Throughput is primarily bounded by Python's `requests` library HTTP overhead per forwarded call. Using async I/O (e.g. `aiohttp`) would push this significantly higher.

---

## Project Structure

```
load_balancer/
├── load_balancer/
│   ├── load_balancer.py     # Core load balancer (routing, health checks)
│   └── Dockerfile           # Container image for the LB
├── backend/
│   └── app/
│       ├── server.py        # Minimal HTTP backend server
│       └── Dockerfile       # Container image for backends
├── test.py                  # Stress test + orchestration script
└── README.md
```

---

## Design Decisions & Trade-offs

| Decision | Rationale |
|---|---|
| **Least Connections over Round Robin** | More accurate under variable request durations |
| **ThreadingHTTPServer** | Simple concurrency without async complexity; good for learning |
| **`threading.Lock` for state** | Prevents race conditions on connection counters |
| **Pull-based health checks** | Simple to implement; 2s polling is sufficient for local setups |
| **`requests` for forwarding** | Easy to read; not optimal for high-throughput production use |

---

## Possible Improvements

- [ ] Round-robin and weighted round-robin strategy options
- [ ] Path-based routing (`/api` → backend group A, `/static` → group B)
- [ ] Sticky sessions (consistent hashing per client IP)
- [ ] Async I/O using `asyncio` + `aiohttp` for much higher RPS
- [ ] Metrics endpoint (`/metrics`) exposing connection counts and health status
- [ ] Docker Compose setup for one-command multi-backend deployment
- [ ] Rate limiting per client IP

---

## License

MIT

import subprocess
import time
import requests
from concurrent.futures import ThreadPoolExecutor

# Input backend ports
ports = input("Enter backend ports (comma separated): ")
ports = [p.strip() for p in ports.split(",")]

# Start backends
backend_procs = []
for i, port in enumerate(ports):
    name = f"Server-{i+1}"
    print(f"Starting {name} on {port}")
    p = subprocess.Popen(["python", "./backend/app/server.py", port, name])
    backend_procs.append(p)

# Start load balancer, passing ports as args
print("Starting load balancer on 8000")
lb_proc = subprocess.Popen(
    ["python", "./load_balancer/load_balancer.py"] + ports)

time.sleep(2)
# ---- Stress test ----
TOTAL = 1000
WORKERS = 50


def hit():
    try:
        requests.get("http://localhost:8000")
    except:
        pass


print(f"\nSending {TOTAL} requests...")

start = time.time()
with ThreadPoolExecutor(max_workers=WORKERS) as ex:
    for _ in range(TOTAL):
        ex.submit(hit)
end = time.time()

print("\nResult:")
print("Time:", round(end - start, 2), "sec")
print("RPS:", round(TOTAL / (end - start), 2))

input("\nPress Enter to stop everything...")

# ---- Cleanup ----
lb_proc.kill()
for p in backend_procs:
    p.kill()

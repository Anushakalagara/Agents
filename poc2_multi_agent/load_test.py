import time
import httpx

URL = "http://127.0.0.1:8000/research"
HEADERS = {"x-api-key": "intern-secret-key"}

payload = {"query": "Compare LangChain and LangGraph for enterprise research"}

latencies = []
errors = 0

for i in range(100):
    start = time.time()
    try:
        response = httpx.post(URL, json=payload, headers=HEADERS, timeout=60.0)
        response.raise_for_status()
        latency = time.time() - start
        latencies.append(latency)
        print(f"Request {i+1}: {latency:.4f}s")
    except Exception as e:
        errors += 1
        print(f"Request {i+1} failed: {e}")

if latencies:
    avg_latency = sum(latencies) / len(latencies)
    sorted_lat = sorted(latencies)
    p95_index = int(0.95 * len(sorted_lat)) - 1
    p95_latency = sorted_lat[max(0, p95_index)]

    print("\nLoad Test Summary")
    print(f"Average latency: {avg_latency:.4f}s")
    print(f"95th percentile latency: {p95_latency:.4f}s")
    print(f"Errors: {errors}")

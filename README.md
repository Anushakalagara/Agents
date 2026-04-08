# POC 2 Multi-Agent Research Assistant

## Setup

Create and activate the virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Run The API

Start the FastAPI server:

```powershell
uvicorn src.api.app:app --reload
```

API will run at:

```text
http://127.0.0.1:8000
```

## Test Endpoints

Status:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/status
```

Research:

```powershell
Invoke-RestMethod `
  -Uri "http://127.0.0.1:8000/research" `
  -Method Post `
  -Headers @{ "x-api-key" = "intern-secret-key" } `
  -ContentType "application/json" `
  -Body '{"query":"Compare LangChain and LangGraph for enterprise research"}'
```

Streaming:

```powershell
Invoke-WebRequest `
  -Uri "http://127.0.0.1:8000/research/stream?query=AI%20research" `
  -Headers @{ "x-api-key" = "intern-secret-key" }
```

## Run Tests

```powershell
.\.venv\Scripts\python.exe -m pytest tests
```

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
import httpx

app = FastAPI(
    title="SROO API Gateway",
    description="Шлюз для микросервисов Центра обработки обращений",
    version="1.0.0"
)

APPEALS_URL = "http://localhost:5001"
EXECUTORS_URL = "http://localhost:5002"
INTEGRATIONS_URL = "http://localhost:5003"

ROUTES = {
    "/appeals": APPEALS_URL,
    "/executors": EXECUTORS_URL,
    "/integrations": INTEGRATIONS_URL,
}


async def proxy_request(method: str, url: str, request: Request):
    headers = dict(request.headers)
    headers.pop("host", None)
    body = await request.body() if method in ("POST", "PUT", "PATCH") else None
    params = dict(request.query_params)

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.request(
                method=method,
                url=url,
                headers=headers,
                content=body,
                params=params
            )
            ct = resp.headers.get("content-type", "")
            if ct.startswith("application/json"):
                return JSONResponse(status_code=resp.status_code, content=resp.json())
            return JSONResponse(status_code=resp.status_code, content={"text": resp.text})
    except httpx.ConnectError:
        raise HTTPException(status_code=503, detail=f"Микросервис недоступен: {url}")
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail=f"Таймаут микросервиса: {url}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка проксирования: {str(e)}")


@app.get("/")
async def root():
    return {
        "service": "SROO API Gateway",
        "version": "1.0.0",
        "routes": {
            "/appeals": "Appeals Service (порт 5001)",
            "/executors": "Executors Service (порт 5002)",
            "/integrations": "Integrations Service (порт 5003)"
        }
    }


@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
async def gateway(path: str, request: Request):
    full_path = "/" + path          # <-- ВОТ ИСПРАВЛЕНИЕ: FastAPI отдаёт path без "/"
    target_url = None
    for prefix, url in ROUTES.items():
        if full_path.startswith(prefix):
            target_url = url + full_path
            break

    if not target_url:
        raise HTTPException(status_code=404, detail=f"Маршрут не найден: {full_path}")

    return await proxy_request(request.method, target_url, request)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
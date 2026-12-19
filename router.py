import os
import json
from fastapi import FastAPI, Request, Response
import httpx

app = FastAPI()

PROVIDERS = [
    {
        "name": "DeepSeek",
        "base_url": "https://api.deepseek.com",
        "api_key": os.getenv("DEEPSEEK_API_KEY", ""),
        "model": "deepseek-chat",
    },
    {
        "name": "Gemini",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "api_key": os.getenv("GEMINI_API_KEY", ""),
        "model": "gemini-3.5-flash-lite",
    },
    {
        "name": "Groq",
        "base_url": "https://api.groq.com/openai/v1",
        "api_key": os.getenv("GROQ_API_KEY", ""),
        "model": "llama-3.3-70b-versatile",
    },
]

SKIP_HEADERS = {"host", "content-length", "transfer-encoding", "connection"}


@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def proxy(path: str, request: Request):
    raw_body = await request.body()
    headers = {
        k: v for k, v in request.headers.items() if k.lower() not in SKIP_HEADERS
    }

    # Remove duplicate leading v1/ so each provider's base_url works cleanly
    clean_path = path.lstrip("/")
    if clean_path.startswith("v1/"):
        clean_path = clean_path[3:]
    query = f"?{request.url.query}" if request.url.query else ""

    async with httpx.AsyncClient(timeout=120.0) as client:
        for p in PROVIDERS:
            headers["authorization"] = f"Bearer {p['api_key'].strip()}"
            url = f"{p['base_url']}/{clean_path}{query}"

            # Swap the "model" field inside the JSON body to match the active provider
            body = raw_body
            if raw_body and request.method == "POST":
                try:
                    data = json.loads(raw_body)
                    if isinstance(data, dict):
                        data.pop("store", None)  # <-- removes the field Gemini rejects
                        if "model" in data:
                            data["model"] = p["model"]
                        body = json.dumps(data).encode("utf-8")
                except ValueError:
                    pass

            try:
                resp = await client.request(
                    request.method, url, content=body, headers=headers
                )
            except httpx.HTTPError as exc:
                print(f"{p['name']} -> network error: {exc}")
                continue

            print(f"{p['name']} -> {resp.status_code}: {resp.text[:140]}")
            if resp.status_code not in (401, 402, 429):
                return Response(
                    content=resp.content,
                    status_code=resp.status_code,
                    media_type=resp.headers.get("content-type", "application/json"),
                )

    return Response(content=b"All providers failed", status_code=502)
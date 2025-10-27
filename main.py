from fastapi import FastAPI, HTTPException, Request, Header, Depends
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import requests
import json
from typing import Optional

app = FastAPI(title="Rx Codex AI Chat API", version="1.0.0")

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

BASE_URL = "https://rxcodexai.com/API/store.php"

def get_auth(authorization: Optional[str] = Header(None)) -> Optional[str]:
    return authorization

def proxy_to_php(action: str, params: dict = None, payload: dict = None, auth: str = None) -> dict:
    full_params = {"action": action}
    if params:
        full_params.update(params)
    headers = {"Content-Type": "application/json"}
    if auth and auth.startswith("Bearer "):
        headers["Authorization"] = auth
    try:
        res = requests.post(BASE_URL, params=full_params, json=payload or {}, headers=headers)
        res.raise_for_status()  # Raises for 4xx/5xx
        return res.json()
    except requests.exceptions.HTTPError as e:
        if e.response.status_code < 500:
            # Return PHP's JSON error for 4xx (per specs: {"error": "Invalid password"})
            return e.response.json() if e.response.headers.get('content-type', '').startswith('application/json') else {"error": "Client error occurred"}
        raise HTTPException(status_code=500, detail="Server error in backend")

# Auth Endpoints (No path params)
@app.post("/api/auth/signup")
async def signup(payload: dict, auth: str = Depends(get_auth)):
    return proxy_to_php("signup", payload=payload, auth=auth)

@app.post("/api/auth/login")
async def login(payload: dict, auth: str = Depends(get_auth)):
    return proxy_to_php("login", payload=payload, auth=auth)

# User Endpoints
@app.delete("/api/users/{user_id}")
async def delete_user(user_id: str, auth: str = Depends(get_auth)):
    return proxy_to_php("delete_user", params={"user_id": user_id}, auth=auth)

# Conversation Endpoints
@app.post("/api/conversations")
async def create_conversation(payload: dict, auth: str = Depends(get_auth)):
    return proxy_to_php("create_conversation", payload=payload, auth=auth)

@app.get("/api/users/{user_id}/conversations")
async def get_user_conversations(user_id: str, auth: str = Depends(get_auth)):
    return proxy_to_php("get_user_conversations", params={"user_id": user_id}, auth=auth)

@app.get("/api/conversations/{conversation_id}")
async def get_conversation(conversation_id: str, auth: str = Depends(get_auth)):
    return proxy_to_php("get_conversation", params={"conversation_id": conversation_id}, auth=auth)

@app.put("/api/conversations/{conversation_id}/title")
async def rename_conversation(conversation_id: str, payload: dict, auth: str = Depends(get_auth)):
    return proxy_to_php("rename_conversation", params={"conversation_id": conversation_id}, payload=payload, auth=auth)

@app.put("/api/conversations/{conversation_id}/favorite")
async def toggle_favorite(conversation_id: str, payload: dict, auth: str = Depends(get_auth)):
    return proxy_to_php("toggle_favorite", params={"conversation_id": conversation_id}, payload=payload, auth=auth)

@app.delete("/api/conversations/{conversation_id}")
async def delete_conversation(conversation_id: str, auth: str = Depends(get_auth)):
    return proxy_to_php("delete_conversation", params={"conversation_id": conversation_id}, auth=auth)

@app.delete("/api/users/{user_id}/conversations")
async def delete_all_conversations(user_id: str, auth: str = Depends(get_auth)):
    return proxy_to_php("delete_all_conversations", params={"user_id": user_id}, auth=auth)

# Message Endpoints
@app.post("/api/conversations/{conversation_id}/messages")
async def add_message(conversation_id: str, payload: dict, auth: str = Depends(get_auth)):
    return proxy_to_php("add_message", params={"conversation_id": conversation_id}, payload=payload, auth=auth)

@app.put("/api/conversations/{conversation_id}/messages/{message_id}/feedback")
async def set_feedback(conversation_id: str, message_id: str, payload: dict, auth: str = Depends(get_auth)):
    return proxy_to_php("set_feedback", params={"conversation_id": conversation_id, "message_id": message_id}, payload=payload, auth=auth)

@app.put("/api/conversations/{conversation_id}/messages/{message_id}")
async def regenerate_message(conversation_id: str, message_id: str, payload: dict, auth: str = Depends(get_auth)):
    return proxy_to_php("regenerate_message", params={"conversation_id": conversation_id, "message_id": message_id}, payload=payload, auth=auth)

@app.put("/api/conversations/{conversation_id}/messages/{message_id}/content")
async def edit_message_content(conversation_id: str, message_id: str, payload: dict, auth: str = Depends(get_auth)):
    return proxy_to_php("edit_message_content", params={"conversation_id": conversation_id, "message_id": message_id}, payload=payload, auth=auth)

# Search Endpoint
@app.get("/api/users/{user_id}/conversations/search")
async def search_conversations(user_id: str, query: str, auth: str = Depends(get_auth)):
    return proxy_to_php("search_conversations", params={"user_id": user_id, "query": query}, auth=auth)

# Export Endpoint
@app.get("/api/export/{user_id}/csv")
async def export_csv(user_id: str, auth: str = Depends(get_auth)):
    return proxy_to_php("export_csv", params={"user_id": user_id}, auth=auth)

@app.get("/")
async def root():
    return {"message": "Rx Codex AI Chat API is running!", "docs": "/docs"}

# Global Error Handler for Proxy 4xx (Per Specs: Return JSON Errors)
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content={"error": exc.detail})
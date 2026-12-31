import asyncio, os, json, uuid, html
from urllib import request, error
from pathlib import Path
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.responses import FileResponse, HTMLResponse 

MCP_URL = "http://127.0.0.1:8001"
HISTORY_DIR = Path("history")
LLM_MODEL = 'deepseek/deepseek-v4.1-flash'
SANDBASE_API_KEY = os.getenv('SANDBASE_API_KEY')
MAX_TOOL_CALLS = 6
TOOLS = [{
            "type": "function",
            "function": {
                "name": "list_files",
                "description": "List available Markdown files"
            }
        },
        {
            "type": "function",
            "function": {
                "name": "read_file",
                "description": "Read a Markdown file",
                "parameters": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}
            }
        },
        {
            "type": "function",
            "function": {
                "name": "create_file",
                "description": "Create a Markdown file and write the content in it",
                "parameters": {"type": "object", "properties": {"name": {"type": "string"}, "content": {"type": "string"}}, "required": ["name", "content"]}
            }
        }]

HISTORY_DIR.mkdir(exist_ok=True)
headers = {"Authorization": f"Bearer {SANDBASE_API_KEY}"}
locks: dict[uuid.UUID, asyncio.Lock] = {}
app = FastAPI()

def request_deepseek(messages: list[dict]):
    for _ in range(MAX_TOOL_CALLS):
        payload = {
            "model": LLM_MODEL,
            "messages": messages,
            "max_tokens": 512,
            "tools": TOOLS,
        }
        req = request.Request(
            url="https://api.sandbase.ai/v1/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST"
        )
        with request.urlopen(req) as response: result = json.loads(response.read().decode("utf-8"))
        message = result["choices"][0]["message"]
        messages.append(message)
        if not message.get("tool_calls"): return message.get("content", ""), messages
        for tool_call in message["tool_calls"]:
            tool_result = execute_tool(tool_call)
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call["id"],
                "content": json.dumps(tool_result)
            })
    return "Maximum tool calls reached.", messages

def history_path(chat_id: uuid.UUID) -> Path:
    return HISTORY_DIR / f"{chat_id}.json"

def load_history(chat_id: uuid.UUID) -> list[dict[str, str]]:
    path = history_path(chat_id)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []

def call_mcp(endpoint: str, method: str = "GET", data = None):
    body = json.dumps(data).encode() if data is not None else None
    req = request.Request(
        f"{MCP_URL}{endpoint}",
        data=body,
        headers={"Content-Type": "application/json"},
        method=method
    )
    with request.urlopen(req) as response: return json.loads(response.read().decode())

def execute_tool(tool_call):
    name = tool_call["function"]["name"]
    args = json.loads(tool_call["function"]["arguments"])
    if name == "create_file":   return call_mcp(f"/files/{args['name']}", "POST", {"content": args["content"]})
    elif name == "list_files":  return call_mcp("/files")
    elif name == "read_file":   return call_mcp(f"/files/{args['name']}")
    else: raise ValueError(f"Unknown tool: {name}")

@app.get("/")
def index(): return FileResponse("index.html")

@app.get("/{chat_id}", response_class=HTMLResponse)
def chat_page(chat_id: uuid.UUID):
    if not history_path(chat_id).exists(): raise HTTPException(404, "Chat not found")
    messages = "".join(
        f'<div class="msg {html.escape(m["role"])}">{html.escape(m["content"])}</div>'
        for m in load_history(chat_id) if m["role"] in ("user", "assistant") and m.get("content")
    )
    page = Path("index.html").read_text(encoding="utf-8")
    return page.replace("<!--messages-->", messages, 1)

@app.websocket("/ws")
async def chat(websocket: WebSocket):
    mcp_connected = False
    try:
        with request.urlopen(f"{MCP_URL}/ping", timeout=3) as response: mcp_connected = (json.loads(response.read())["status"] == "ok")
    except Exception: pass
    await websocket.accept()
    await websocket.send_json({"event": "mcp_status", "connected": mcp_connected})
    chat_id = None
    raw_id = websocket.query_params.get("id")
    if raw_id:
        try: chat_id = uuid.UUID(raw_id)
        except ValueError: pass
        if chat_id is None or not history_path(chat_id).exists():
            await websocket.close(code=1008)
            return
        
    system = {"role": "system", "content": "You are Claude Opus 5.5, my helpful assistant."}
    try:
        while True:
            user_message = await websocket.receive_text()
            current_id = chat_id or uuid.uuid4()
            async with locks.setdefault(current_id, asyncio.Lock()):
                candidate = load_history(current_id) + [{"role": "user", "content": user_message}]
                try: answer, messages = await asyncio.to_thread(request_deepseek, [system, *candidate])           
                except (error.HTTPError, error.URLError, KeyError, IndexError, ValueError) as e:
                    print(f"API error: {e}")
                    await websocket.send_json({"Error": "The reply failed."})
                    continue
                history = messages[1:]
                history_path(current_id).write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")
            chat_id = current_id
            await websocket.send_json({"id": str(chat_id), "answer": answer})
    except WebSocketDisconnect: print("Client disconnected")
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from typing import Any

MARKDOWN_DIR = Path("markdown")
MARKDOWN_DIR.mkdir(parents=True, exist_ok=True)

class CreateFileRequest(BaseModel): content: str
app = FastAPI()

def md_path(name: str) -> Path:
    path = MARKDOWN_DIR / name
    if path.parent != MARKDOWN_DIR or path.suffix.lower() != ".md": raise HTTPException(400, "Invalid file name") 
    return path

@app.get("/")
def do_ping(): return RedirectResponse(url="/ping", status_code=307)

@app.get("/ping")
def test_connection(): return {"status": "ok"}

@app.get("/files")
def list_md_files() -> list[str]:
    return sorted(p.name for p in MARKDOWN_DIR.iterdir() if p.is_file() and p.suffix.lower() == ".md")

@app.get("/files/{name}")
def read_md_file(name: str) -> dict[str, Any]:
    path = md_path(name)
    if not path.is_file(): return {"name": name, "content": [{"type": "text", "text": "Markdown file not found"}], "isError": "true" }
    return {"name": name, "content": path.read_text(encoding="utf-8")}

@app.post("/files/{name}", status_code=201)
def create_md_file(name: str, request: CreateFileRequest) -> dict[str, Any]:
    path = md_path(name)
    try:
        with path.open("x", encoding="utf-8") as f: f.write(request.content)
    except FileExistsError: return {"name": name, "content": [{"type": "text", "text": "File not found"}], "isError": "true" }
    return {"name": name, "content": request.content}

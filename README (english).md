You are reading the english version. Click ![here](./README.md) to change to russian.

# Qwan 3.67

A web-based chat application with a FastAPI backend, vanilla JavaScript, and an HTTP server (referred to as MCP in this project) for managing local Markdown files. The model can browse, read, and create these files directly during a conversation.

## Features

- WebSocket-based messaging.
- A separate URL for each chat (`/{chat_id}`), with conversation history saved in `history/`.
- Model tools for working with `.md` files in the `markdown/` directory.
- MCP server connection status indicator.

## Project Structure

```text
.
├── chat_server.py   # chat server and model requests
├── mcp_server.py    # file management server
├── index.html       # user interface
├── history/         # chat histories (created automatically)
├── markdown/        # Markdown files (created automatically)
└── .env             # API key and model name storage
```

## Requirements

- Python **3.15**.
- `fastapi[standard]`.
- An API key from [sandbase.ai](https://sandbase.ai).

## Installation

In PowerShell, from the project directory:

```powershell
py -3.15 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install "fastapi[standard]"
$env:SANDBASE_API_KEY = "your_api_key"
```

## Running the Application

Run both commands from the project directory, as the file paths are relative.

First terminal — MCP server:

```powershell
.\.venv\Scripts\Activate.ps1
fastapi dev mcp_server.py --port 8001
```

Second terminal — chat server:

```powershell
.\.venv\Scripts\Activate.ps1
$env:SANDBASE_API_KEY = "your_api_key"
fastapi dev chat_server.py --port 8000
```

Open <http://127.0.0.1:8000> in your browser.

The model is configured in `chat_server.py` (default: `deepseek/deepseek-v4.1-flash`).

## Demo

![Demo video](./video.gif)

## MCP Server HTTP API

| Method and Path | Description |
| --- | --- |
| `GET /ping` | Check server availability |
| `GET /files` | List `.md` files |
| `GET /files/{name}` | Read a file |
| `POST /files/{name}` | Create a file using the JSON `content` field (existing files are not overwritten) |

The chat server provides the model with the `list_files`, `read_file`, and `create_file` tools, then executes the corresponding HTTP requests.

Each response is limited to `MAX_TOOL_CALLS` model requests.

This is a conventional REST API, not an implementation of the Model Context Protocol (MCP).

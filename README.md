Вы читаете описание на русском языке. Нажмите ![здесь](./README%20(english).md), чтобы переключиться на английский.

# Qwan 3.67

Веб-чат с FastAPI-бэкендом, обычным JavaScript и HTTP-сервером (в проекте он называется MCP) для локальных Markdown-файлов. Модель может просматривать, читать и создавать эти файлы прямо во время разговора.
 
## Возможности
 
- Обмен сообщениями через WebSocket.
- Отдельный адрес для каждого чата (`/{chat_id}`), история сохраняется в `history/`.
- Инструменты модели для работы с `.md` файлами в папке `markdown/`.
- Индикация подключения к MCP-серверу.
 
## Структура проекта
 
```text
.
├── chat_server.py   # чат-сервер и обращения к модели
├── mcp_server.py    # сервер для работы с файлами
├── index.html       # интерфейс
├── history/         # истории чатов (создаётся автоматически)
├── markdown/        # Markdown-файлы (создаётся автоматически)
└── .env             # Место сохранения API-ключа и названия модели 
```
 
## Требования
 
- Python **3.15**.
- `fastapi[standard]`.
- API-ключ платформы [sandbase.ai](https://sandbase.ai).
 
## Установка
 
В PowerShell, из папки проекта:
 
```powershell
py -3.15 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install "fastapi[standard]"
$env:SANDBASE_API_KEY = "ваш_апи_ключ"
```
 
## Запуск
 
Обе команды запускайте из папки проекта: пути к файлам относительные.
 
Первый терминал — MCP-сервер:
 
```powershell
.\.venv\Scripts\Activate.ps1
fastapi dev mcp_server.py --port 8001
```
 
Второй терминал — чат-сервер:
 
```powershell
.\.venv\Scripts\Activate.ps1
./venv/scripts/activate
$env:SANDBASE_API_KEY = "ваш_апи_ключ"
fastapi dev chat_server.py --port 8000
```
 
Откройте <http://127.0.0.1:8000>.
 
Модель задана в `chat_server.py` (по умолчанию `deepseek/deepseek-v4.1-flash`).
 
## Демонстрация
![Видео демонстрации работы](./video.gif)
 
## HTTP API MCP-сервера
 
| Метод и путь | Назначение |
| --- | --- |
| `GET /ping` | проверка доступности |
| `GET /files` | список `.md` файлов |
| `GET /files/{name}` | чтение файла |
| `POST /files/{name}` | создание файла, JSON-поле `content` (существующий файл не перезаписывается) |
 
Чат передаёт модели инструменты `list_files`, `read_file` и `create_file`, затем выполняет соответствующий HTTP-запрос. За один ответ — не более  ```MAX_TOOL_CALLS``` обращений к модели.
 
Это обычный REST API, а не реализация протокола Model Context Protocol.
 

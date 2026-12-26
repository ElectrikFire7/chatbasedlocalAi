# QwenServer

A self-hosted chat app for a Qwen model running on [Ollama](https://ollama.com). It has a FastAPI backend, a React web UI and MongoDB for storage.

## Features

- Sign up and log in (passwords hashed with Argon2)
- Multiple chat sessions per user, with saved history
- Optional web search and page fetching through Ollama's hosted tools
- The built web UI is served by the API, so one process runs the whole app

## Requirements

- Python 3.10+
- Node.js 20.19+ or 22.12+
- [Ollama](https://ollama.com/download)
- MongoDB running as a **replica set** (the app uses transactions, which a standalone server does not support). A single-node replica set or MongoDB Atlas works.

## Setup

### 1. Model

```sh
ollama pull qwen3.5:9b
```

### 2. MongoDB

For a local single-node replica set, start `mongod` with `--replSet rs0`, then run this once:

```sh
mongosh --eval "rs.initiate()"
```

### 3. Configuration

Create `server/.env`. Every value is optional; these are the defaults:

```ini
MONGO_URI=mongodb://localhost:27017
MONGO_DB=qdev
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen3.5:9b
# Set to enable web search and fetch
OLLAMA_API_KEY=
```

| Variable | Default | Purpose |
| --- | --- | --- |
| `OLLAMA_TIMEOUT` | `120` | Model request timeout, in seconds |
| `OLLAMA_KEEP_ALIVE` | `5m` | How long the model stays loaded |
| `OLLAMA_TEMPERATURE` | `0.7` | Sampling temperature |
| `OLLAMA_NUM_CTX` | `8192` | Context window size |
| `OLLAMA_THINK` | `false` | Enable model reasoning |
| `WEBUI_DIST` | `webui/dist` | Location of the built web UI |

### 4. Build the web UI

```sh
cd webui
npm install
npm run build
```

### 5. Run the server

```sh
cd server
python -m venv .venv
.venv\Scripts\activate      # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

Open http://localhost:8000. Interactive API docs are at http://localhost:8000/docs.

## Development

With the server running, start the Vite dev server for hot reload:

```sh
cd webui
npm run dev
```

The UI is then at http://localhost:5173 and calls the API on port 8000. Set `VITE_API_URL` to point it elsewhere. Lint with `npm run lint`.

## API

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/health` | Server and MongoDB status |
| `POST` | `/auth/signup` | Create an account |
| `POST` | `/auth/login` | Log in |
| `POST` | `/chat/prompt` | Send a prompt (omit `chatSessionId` to start a chat) |
| `GET` | `/chat/sessions?userId=` | List a user's chats |
| `GET` | `/chat/sessions/{id}/messages?userId=` | Get a chat's messages |
| `DELETE` | `/chat/sessions/{id}` | Delete a chat |

## Project layout

```
server/
  run.py          Entry point
  app/
    api/          Routes
    services/     Business logic
    entities/     Data models
    database/     MongoDB connection and indexes
    llm/          Ollama agent and web tools
    core/         Config and errors
webui/            React + Redux app (Vite)
tests/            Manual web search script
```

## Security

This project is meant for local use and is **not ready to be exposed to untrusted networks**:

- There are no session tokens. The API trusts the `userId` sent by the client.
- Deleting a chat does not check who owns it.
- `run.py` listens on `0.0.0.0` with auto-reload on, so other devices on your network can reach it.

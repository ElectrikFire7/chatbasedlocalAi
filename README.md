# QwenServer

A self-hosted chat app for a Qwen model running on [Ollama](https://ollama.com). It has a FastAPI backend, a React web UI and MongoDB for storage.

## Features

- Sign up and log in (passwords hashed with Argon2)
- Multiple chat sessions per user, with saved history
- Attach text files, PDFs with text, and PNG or JPEG images (up to 10 MB each, 5 per message)
- Web search, image search and page reading, free through DuckDuckGo (`ddgs`), with swappable providers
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
# Web search providers, tried in order; leave empty to disable
SEARCH_PROVIDERS=duckduckgo
```

| Variable | Default | Purpose |
| --- | --- | --- |
| `OLLAMA_TIMEOUT` | `120` | Model request timeout, in seconds |
| `OLLAMA_KEEP_ALIVE` | `5m` | How long the model stays loaded |
| `OLLAMA_TEMPERATURE` | `0.7` | Sampling temperature |
| `OLLAMA_NUM_CTX` | `32768` | Context window size |
| `OLLAMA_THINK` | `false` | Enable model reasoning |
| `READER_MODEL` | same as `OLLAMA_MODEL` | Model that screens web text |
| `IMAGE_SECRET` | generated | Key that signs images (saved to `server/.image_secret`) |
| `FETCH_USER_AGENT` | generic | Sent with page and image downloads. Wikipedia refuses them unless it includes a contact |
| `SEARCH_MAX_RESULTS` | `5` | Results per search |
| `SEARCH_TIMEOUT` | `15` | Search and page download timeout, in seconds |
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

Open http://localhost:8001. Interactive API docs are at http://localhost:8001/docs.

## Development

With the server running, start the Vite dev server for hot reload:

```sh
cd webui
npm run dev
```

The UI is then at http://localhost:5173 and calls the API on port 8001. Set `VITE_API_URL` to point it elsewhere. Lint with `npm run lint`.

## Web search

For how the agent, its tools and the safety check fit together, see [LLM pipelines](server/app/llm/README.md).

The model decides when to search. Search queries are sent to outside search engines, and pages are downloaded by your server.

`ddgs` is an unofficial library, so it can be rate-limited or stop working. To add another source, subclass `SearchProvider` in `server/app/llm/search/`, register it in `PROVIDERS` in that package's `__init__.py` and list it in `SEARCH_PROVIDERS`, for example `duckduckgo,yourprovider`. If one fails, the next is tried.

### Protection against hostile web pages

- The chat model never sees raw web text. A second call with no tools or history flags instructions aimed at an AI and passes on short facts. This lowers the risk of prompt injection but cannot rule it out.
- The chat window only loads images the server signed, and only addresses returned by image search or found on a page that was read can be signed.

## Files

Attached files are stored in MongoDB (GridFS) and listed beside the chat, where you can delete them permanently. Replies already written about a file stay in the chat.

The model sees the newest files first, up to about 40,000 characters of text and 5 images; the list shows which are in context. Web search is off while a chat has files in context. Scanned PDFs, Word and Excel files aren't supported. Uploads that are never sent are removed after 24 hours, at the next server start or upload.

## API

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/health` | Server and MongoDB status |
| `GET` | `/image?url=&sig=` | Load a signed image |
| `POST` | `/chat/attachments` | Upload a file (multipart: `userId`, `file`) |
| `GET` | `/chat/attachments?userId=&chatSessionId=` | List a chat's files |
| `DELETE` | `/chat/attachments/{id}?userId=` | Permanently delete a file |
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
      search/     Search providers and page fetcher
    core/         Config and errors
webui/            React + Redux app (Vite)
tests/            Manual web search script
```

## Security

This project is meant for local use and is **not ready to be exposed to untrusted networks**:

- There are no session tokens. The API trusts the `userId` sent by the client.
- Deleting a chat does not check who owns it.
- `run.py` listens on `0.0.0.0` with auto-reload on, so other devices on your network can reach it.

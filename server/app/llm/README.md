# LLM pipelines

How a prompt becomes a reply. There are two model roles, both served by Ollama:

| Role | Code | Sees | Tools |
| --- | --- | --- | --- |
| **Chat agent** | [agent.py](agent.py) | System prompt, chat history, user prompt, tool results | `web_search`, `web_fetch`, `image_search` |
| **Reader** | [reader.py](reader.py) | One request and raw web text | None |

The reader exists so that the model holding the conversation and the tools never reads raw web pages.

## Chat turn

```mermaid
flowchart TD
    P[User prompt] --> H["chat_service: load last 20 exchanges"]
    H --> A[Chat agent]
    A -->|tool call| T["Tools (tools.py)"]
    T -->|result| A
    A -->|final reply| S["image_service: sign img:N"]
    S --> D[(Save prompt and reply)]
    D --> U[Chat window]
```

1. [chat_service.py](../services/chat_service.py) rebuilds the history from MongoDB and creates an `Agent` for this turn.
2. `Agent.run()` adds the tool instructions to the system prompt and calls the model.
3. While the model asks for tools, the agent runs them and returns the results, for up to 3 rounds (`MAX_TOOL_ROUNDS`). If it still wants more, it is called once without tools to force an answer.
4. Image references in the reply are turned into signed links.
5. The prompt and final reply are saved. Tool calls and results are not.

Attached files are added to the user message they were sent with ([attachment_service.py](../services/attachment_service.py)), newest first within a size budget. While any file is in context, the agent gets no web tools.

If a search provider isn't configured (`SEARCH_PROVIDERS` is empty), the agent gets no tools and answers from the model alone.

## Tool pipelines

### web_search

```mermaid
flowchart LR
    Q[Query] --> P[Search provider] --> R[Reader] --> F["URL + short facts"]
```

Results the reader flags are dropped. Only the URLs of the remaining results can be fetched.

### web_fetch

```mermaid
flowchart LR
    U[URL] --> C{Allowed?} -->|yes| D[Download page] --> R[Reader] --> F["Facts + image IDs"]
    C -->|no| X[Refused]
```

A URL is allowed only if it was in the user's prompt or in this turn's search results. The downloader ([search/fetcher.py](search/fetcher.py)) accepts public addresses only and drops text the markup marks as hidden.

### image_search

```mermaid
flowchart LR
    Q[Query] --> P[Search provider] --> I["Image IDs: img:1, img:2"]
```

No web text reaches the model, so the reader isn't involved. The model doesn't see the pictures.

## Images

The model never handles an image address:

1. A tool stores the address in `Agent.images` and gives the model `![description](img:1)`.
2. The model copies that line into its reply.
3. [image_service.py](../services/image_service.py) replaces `img:1` with `/image?url=...&sig=...`. Other inline images are replaced with "image unavailable".
4. [The `/image` route](../api/image.py) checks the signature, then downloads and returns the picture.
5. The chat window loads only `/image` links.

## Safeguards and limits

- Web text is wrapped in random tags and the reader must answer in a fixed JSON shape. If it fails or gives no verdict, the content is blocked.
- The reader is a language model reading hostile text. It lowers the risk of prompt injection but can be fooled, and it doesn't check whether facts are true.
- Each search and page read costs an extra model call.

## Search providers

[search/](search/) holds the providers, tried in the order listed in `SEARCH_PROVIDERS`. The next one is used if a provider fails or returns nothing.

To add one, subclass `SearchProvider` ([search/base.py](search/base.py)) and register it in `PROVIDERS` ([search/\_\_init\_\_.py](search/__init__.py)). `search()` is required; `images()` and `fetch()` are optional.

## Settings

Set in `server/.env`; defaults are in [config.py](config.py).

| Variable | Used by |
| --- | --- |
| `OLLAMA_MODEL` | Chat agent |
| `READER_MODEL` | Reader (defaults to `OLLAMA_MODEL`) |
| `SEARCH_PROVIDERS`, `SEARCH_MAX_RESULTS`, `SEARCH_TIMEOUT` | Tools |
| `FETCH_USER_AGENT` | Page and image downloads |

## Not wired up yet

- `Agent.stream()` streams a reply without tools. The chat API doesn't use it.
- Sessions have a `compressedContext` field that is added to the system prompt, but nothing generates it.

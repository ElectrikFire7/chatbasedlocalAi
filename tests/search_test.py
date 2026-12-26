import os
from ollama import Client

API_KEY = "your_ollama_api_key"

client = Client(
    host="https://ollama.com",
    headers={
        "Authorization": f"Bearer {API_KEY}"
    }
)

results = client.web_search(
    query="Latest FastAPI documentation",
    max_results=5
)

for result in results.results:
    print(f"\nTitle: {result.title}")
    print(f"URL: {result.url}")
    print(f"Content: {result.content}")
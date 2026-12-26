from collections.abc import Iterator
from datetime import date

from ollama import Client

from app.llm import config
from app.llm import tools as tools_module

MAX_TOOL_ROUNDS = 3


class Agent:
    """A simple agent for making calls to the Qwen model served by local Ollama.

    Keeps its own message history, so successive `run()` calls form a conversation.
    Use `reset()` to start over, or pass `history` to resume a stored conversation.
    """

    def __init__(
        self,
        system_prompt: str | None = None,
        model: str = config.OLLAMA_MODEL,
        history: list[dict] | None = None,
    ):
        self.model = model
        self.client = Client(host=config.OLLAMA_BASE_URL, timeout=config.OLLAMA_TIMEOUT)
        self.system_prompt = system_prompt
        self.history: list[dict] = list(history) if history else []
        self.images: list[str] = []  # image addresses the last reply may show, as img:1, img:2, ...

    def _messages(self, prompt: str, files: str = "", file_images: list[bytes] | None = None) -> list[dict]:
        # read on every call, so a long-running server doesn't keep yesterday's date
        today = f"Today's date is {date.today():%A, %d %B %Y}."
        system = f"{self.system_prompt}\n\n{today}" if self.system_prompt else today
        messages = [{"role": "system", "content": system}]
        messages.extend(self.history)
        message = {"role": "user", "content": f"{prompt}\n\n{files}" if files else prompt}
        if file_images:
            message["images"] = file_images
        messages.append(message)
        return messages

    def _chat(self, messages: list[dict], stream: bool, tools: list | None = None):
        return self.client.chat(
            model=self.model,
            messages=messages,
            stream=stream,
            tools=tools,
            think=config.OLLAMA_THINK,
            options=config.OLLAMA_OPTIONS,
            keep_alive=config.OLLAMA_KEEP_ALIVE,
        )

    def run(
        self, prompt: str, use_tools: bool = True, files: str = "", file_images: list[bytes] | None = None
    ) -> str:
        """Send a prompt, return the full reply and remember the exchange.

        With web tools enabled (a search provider configured), the model may call web_search (and
        web_fetch, if the prompt contains a URL) for up to MAX_TOOL_ROUNDS rounds first.
        Only the final question/answer is kept in history, not the tool traffic.
        """
        self.images.clear()
        tools = tools_module.build_tools(prompt, self.images) if use_tools else {}
        messages = self._messages(prompt, files, file_images)
        if tools and messages[0]["role"] == "system":
            messages[0] = {**messages[0], "content": messages[0]["content"] + tools_module.TOOL_INSTRUCTIONS}
        elif tools:
            messages.insert(0, {"role": "system", "content": tools_module.TOOL_INSTRUCTIONS.strip()})

        response = self._chat(messages, stream=False, tools=list(tools.values()) or None)
        for _ in range(MAX_TOOL_ROUNDS):
            calls = response.message.tool_calls
            if not calls:
                break
            messages.append(response.message)
            for call in calls:
                fn = tools.get(call.function.name)
                try:
                    result = fn(**call.function.arguments) if fn else f"Unknown tool: {call.function.name}"
                except Exception as e:  # bad arguments from the model, etc.
                    result = f"Tool error: {e}"
                messages.append({"role": "tool", "tool_name": call.function.name, "content": str(result)})
            response = self._chat(messages, stream=False, tools=list(tools.values()) or None)
        else:
            if response.message.tool_calls:  # still wanting tools: force a final answer without them
                response = self._chat(messages, stream=False)
        reply = response.message.content or ""
        self.history += [
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": reply},
        ]
        return reply

    def stream(self, prompt: str) -> Iterator[str]:
        """Yield the reply chunk by chunk; the exchange is remembered once finished."""
        parts: list[str] = []
        for chunk in self._chat(self._messages(prompt), stream=True):
            text = chunk.message.content or ""
            if text:
                parts.append(text)
                yield text
        self.history += [
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": "".join(parts)},
        ]

    def reset(self) -> None:
        self.history.clear()

    def is_available(self) -> bool:
        """True if the Ollama server is reachable and the model has been pulled."""
        try:
            names = {m.model for m in self.client.list().models}
        except Exception:
            return False
        return self.model in names or f"{self.model}:latest" in names

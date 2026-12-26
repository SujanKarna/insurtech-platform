import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from src.aub_rag.generation.provider import LLMProvider


class OllamaLLMProvider(LLMProvider):
    """Generate responses using a locally running Ollama model."""

    def __init__(
        self,
        base_url: str,
        model_name: str,
        temperature: float = 0.1,
        num_predict: int = 512,
        keep_alive: str = "10m",
        timeout_seconds: int = 180,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model_name = model_name
        self.temperature = temperature
        self.num_predict = num_predict
        self.keep_alive = keep_alive
        self.timeout_seconds = timeout_seconds

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> str:
        """Generate a response using Ollama's chat API."""

        if not isinstance(system_prompt, str) or not system_prompt.strip():
            raise ValueError("System prompt must not be empty.")

        if not isinstance(user_prompt, str) or not user_prompt.strip():
            raise ValueError("User prompt must not be empty.")

        url = f"{self.base_url}/api/chat"

        payload = {
            "model": self.model_name,
            "messages": [
                {
                    "role": "system",
                    "content": system_prompt,
                },
                {
                    "role": "user",
                    "content": user_prompt,
                },
            ],
            "stream": False,
            "keep_alive": self.keep_alive,
            "options": {
                "temperature": self.temperature,
                "num_predict": self.num_predict,
            },
        }

        request = Request(
            url=url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urlopen(
                request,
                timeout=self.timeout_seconds,
            ) as response:
                result = json.loads(
                    response.read().decode("utf-8")
                )

        except HTTPError as exc:
            error_body = exc.read().decode(
                "utf-8",
                errors="replace",
            )
            raise RuntimeError(
                f"Ollama returned HTTP {exc.code}: {error_body}"
            ) from exc

        except URLError as exc:
            raise ConnectionError(
                f"Could not connect to Ollama at {self.base_url}. "
                "Check whether Ollama is running."
            ) from exc

        except TimeoutError as exc:
            raise TimeoutError(
                "Ollama generation request timed out."
            ) from exc

        message = result.get("message")

        if not isinstance(message, dict):
            raise ValueError(
                "Invalid Ollama response: missing message object."
            )

        content = message.get("content")

        if not isinstance(content, str) or not content.strip():
            raise ValueError(
                "Ollama returned an empty response."
            )

        return content.strip()
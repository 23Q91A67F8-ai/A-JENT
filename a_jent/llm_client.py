"""OpenAI-compatible client for hosted Llama 3.3 inference."""
from __future__ import annotations
import os
import requests

class LLMError(RuntimeError):
    pass

class LlamaClient:
    def __init__(self):
        self.base_url = os.getenv("LLAMA_API_BASE_URL", "").rstrip("/")
        self.api_key = os.getenv("LLAMA_API_KEY", "")
        self.model = os.getenv("LLAMA_MODEL", "llama-3.3-70b-versatile")
        self.timeout = float(os.getenv("LLAMA_TIMEOUT_SECONDS", "45"))

    @property
    def configured(self):
        return bool(self.base_url and self.api_key)

    def chat(self, messages, *, temperature=0.2, max_tokens=900):
        if not self.configured:
            raise LLMError("Llama provider is not configured. Set LLAMA_API_BASE_URL and LLAMA_API_KEY.")
        url = self.base_url if self.base_url.endswith("/chat/completions") else self.base_url + "/chat/completions"
        try:
            response = requests.post(
                url,
                headers={"Authorization": "Bearer " + self.api_key, "Content-Type": "application/json"},
                json={"model": self.model, "messages": messages, "temperature": temperature, "max_tokens": max_tokens},
                timeout=self.timeout,
            )
            response.raise_for_status()
            payload = response.json()
            return payload["choices"][0]["message"]["content"]
        except (requests.RequestException, KeyError, IndexError, ValueError) as exc:
            raise LLMError("Llama provider request failed: " + str(exc)) from exc

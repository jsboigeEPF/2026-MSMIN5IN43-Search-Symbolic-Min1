import json
import os
import socket
import time
from typing import Any, Dict, Optional
from openai import OpenAI
from dotenv import load_dotenv


def _force_ipv4() -> None:
    orig_getaddrinfo = socket.getaddrinfo
    socket.getaddrinfo = lambda *args, **kwargs: [
        entry for entry in orig_getaddrinfo(*args, **kwargs) if entry[0] == socket.AF_INET
    ]


class LLMClient:
    def __init__(self, backend: Optional[str] = None, model: Optional[str] = None) -> None:
        self.backend = (backend or os.getenv("LLM_BACKEND", "mock")).lower()
        if self.backend == "openrouter":
            _force_ipv4()
            api_key = os.getenv("OPENROUTER_API_KEY", "")
            base_url = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
            self.model = model or os.getenv("OPENROUTER_MODEL", "qwen/qwen3-14b")
            self.client = OpenAI(api_key=api_key, base_url=base_url, timeout=30.0)
        elif self.backend == "groq":
            api_key = os.getenv("GROQ_API_KEY", "")
            base_url = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1")
            self.model = model or os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
            self.client = OpenAI(api_key=api_key, base_url=base_url, timeout=30.0)
        else:
            self.backend = "mock"
            self.model = model or "mock-model"
            self.client = None

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        response_format: Optional[Dict[str, Any]] = None,
        temperature: float = 0.2,
    ) -> Dict[str, Any]:
        t0 = time.perf_counter()

        if self.backend == "mock":
            latency_ms = round((time.perf_counter() - t0) * 1000, 2)
            content = self._mock_reply(user_prompt, response_format)
            tokens_est = max(1, len((system_prompt + user_prompt + content).split()))
            return {
                "text": content,
                "latency_ms": latency_ms,
                "prompt_tokens": tokens_est,
                "completion_tokens": max(1, len(content.split())),
                "total_tokens": tokens_est + max(1, len(content.split())),
            }

        kwargs: Dict[str, Any] = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
            "max_tokens": 2048,
        }
        if self.backend == "openrouter":
            kwargs["extra_body"] = {
                "reasoning": {"effort": "low"},
                "include_reasoning": False,
            }
        if response_format is not None:
            kwargs["response_format"] = response_format

        try:
            resp = self.client.chat.completions.create(**kwargs)
        except Exception as exc:
            raise RuntimeError(f"Échec appel API ({self.backend} / {self.model}) : {exc}") from exc

        latency_ms = round((time.perf_counter() - t0) * 1000, 2)
        text = resp.choices[0].message.content or ""
        usage = resp.usage

        return {
            "text": text,
            "latency_ms": latency_ms,
            "prompt_tokens": getattr(usage, "prompt_tokens", 0) or 0,
            "completion_tokens": getattr(usage, "completion_tokens", 0) or 0,
            "total_tokens": getattr(usage, "total_tokens", 0) or 0,
        }

    def _mock_reply(self, user_prompt: str, response_format: Optional[Dict[str, Any]]) -> str:
        lower = user_prompt.lower()
        if "réunions" in lower or "salle_a" in lower:
            return json.dumps({
                "schedule": [
                    {"task": "T1", "room": "Salle_B", "start_hour": 9},
                    {"task": "T2", "room": "Salle_B", "start_hour": 11},
                    {"task": "T3", "room": "Salle_A", "start_hour": 11},
                ]
            })
        if "logs" in lower or "filtre" in lower or "incidents" in lower:
            return 'FILTER service == "auth" AND status == "error" ORDER BY latency_ms DESC LIMIT 10'
        return json.dumps({
            "title": "Incident identifié",
            "priority": "high",
            "estimated_hours": 4.0,
            "tags": ["incident", "ops"],
            "requires_escalation": True,
        })

    def __init__(self, backend: Optional[str] = None, model: Optional[str] = None) -> None:
        load_dotenv(override=True)
        self.backend = (backend or os.getenv("LLM_BACKEND", "mock")).lower()
        if self.backend == "openrouter":
            _force_ipv4()
            api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
            if not api_key:
                raise ValueError("OPENROUTER_API_KEY est vide ou absente dans .env")
            base_url = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
            self.model = model or os.getenv("OPENROUTER_MODEL", "qwen/qwen3-14b")
            self.client = OpenAI(api_key=api_key, base_url=base_url, timeout=30.0)
        elif self.backend == "groq":
            api_key = os.getenv("GROQ_API_KEY", "").strip()
            if not api_key:
                raise ValueError("GROQ_API_KEY est vide ou absente dans .env")
            base_url = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1")
            self.model = model or os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
            self.client = OpenAI(api_key=api_key, base_url=base_url, timeout=30.0)
        else:
            self.backend = "mock"
            self.model = model or "mock-model"
            self.client = None
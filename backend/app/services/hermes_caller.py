"""
Hermes Caller — Bridge to Hermes Agent API Server
Phase: 0 — HTTP client for Scheme A integration

Prerequisites:
    1. Install Hermes Agent on Windows
    2. Run `hermes setup` to configure LLM provider
    3. Enable API server in ~/.hermes/.env: API_SERVER_ENABLED=true
    4. Start gateway: hermes gateway start
"""

import json
import logging
from typing import AsyncGenerator

import httpx

from app.config import Settings, get_settings

logger = logging.getLogger(__name__)


class HermesCaller:
    """Async HTTP client for Hermes Agent API Server."""

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()
        self.client = httpx.AsyncClient(
            base_url=self.settings.HERMES_API_BASE_URL,
            timeout=self.settings.HERMES_TIMEOUT,
            headers=self._auth_headers(),
        )

    def _auth_headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.settings.HERMES_API_KEY:
            headers["Authorization"] = f"Bearer {self.settings.HERMES_API_KEY}"
        return headers

    async def health_check(self) -> dict:
        """Check if Hermes API Server is alive."""
        try:
            resp = await self.client.get("/health")
            resp.raise_for_status()
            return {"status": "ok", "detail": resp.json()}
        except Exception as exc:
            logger.warning("Hermes API Server health check failed: %s", exc)
            return {"status": "unreachable", "error": str(exc)}

    async def chat_completions(
        self,
        messages: list[dict],
        model: str | None = None,
    ) -> dict:
        """Call Hermes /v1/chat/completions (non-streaming)."""
        payload = {
            "model": model or "default",
            "messages": messages,
            "stream": False,
        }
        logger.info("Sending chat completion request to Hermes: %s", payload)
        resp = await self.client.post("/v1/chat/completions", json=payload)
        resp.raise_for_status()
        return resp.json()

    async def chat_completions_stream(
        self,
        messages: list[dict],
        model: str | None = None,
    ) -> AsyncGenerator[str, None]:
        """
        Stream Hermes /v1/chat/completions responses (OpenAI-compatible SSE).
        Yields raw SSE data lines (without 'data: ' prefix).
        """
        payload = {
            "model": model or "default",
            "messages": messages,
            "stream": True,
        }
        logger.info("Sending streaming chat completion request to Hermes: %s", payload)
        async with self.client.stream(
            "POST",
            "/v1/chat/completions",
            json=payload,
            headers={"Accept": "text/event-stream", "Content-Type": "application/json"},
        ) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if line.startswith("data: "):
                    data = line[6:]
                    if data == "[DONE]":
                        break
                    yield data
                elif line == "":
                    continue

    async def start_run(self, prompt: str) -> dict:
        """Start a new agent run via /v1/runs."""
        payload = {"prompt": prompt, "agent": self.settings.HERMES_AGENT_NAME}
        resp = await self.client.post("/v1/runs", json=payload)
        resp.raise_for_status()
        return resp.json()

    async def get_run_events(self, run_id: str) -> AsyncGenerator[str, None]:
        """Stream run events via SSE."""
        async with self.client.stream("GET", f"/v1/runs/{run_id}/events") as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if line.startswith("data: "):
                    yield line[6:]

    async def submit_approval(self, run_id: str, approved: bool, comment: str = "") -> dict:
        """Submit approval response for HITL pause."""
        payload = {"approved": approved, "comment": comment}
        resp = await self.client.post(f"/v1/runs/{run_id}/approval", json=payload)
        resp.raise_for_status()
        return resp.json()

    async def _parse_sse_stream(self, resp: httpx.Response) -> AsyncGenerator[str, None]:
        """Helper to parse SSE response."""
        async for line in resp.aiter_lines():
            if line.startswith("data: "):
                yield line[6:]

    async def close(self) -> None:
        await self.client.aclose()


# Singleton
_hermes_caller: HermesCaller | None = None


async def get_hermes_caller() -> HermesCaller:
    global _hermes_caller
    if _hermes_caller is None:
        _hermes_caller = HermesCaller()
    return _hermes_caller

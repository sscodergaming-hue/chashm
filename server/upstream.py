"""Validation helpers and a thin HTTP client for an OpenAI-compatible upstream."""
from __future__ import annotations

import http.client
import json
import re
import time
from typing import Any
from urllib.parse import urlparse

MAX_MESSAGES = 40
MAX_TEXT_CHARS = 12000
MAX_SYSTEM_CHARS = 8000
MAX_IMAGES = 2
MAX_IMAGE_DATA_CHARS = 12_000_000
DATA_IMAGE_RE = re.compile(r"^data:image/(png|jpe?g|webp);base64,[A-Za-z0-9+/=\r\n]+$")


class MessageError(ValueError):
    """Invalid chat payload (maps to HTTP 400)."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def sanitize_messages(raw: Any) -> list[dict[str, Any]]:
    """Validate and normalize an OpenAI-style message list.

    Only data-URL images are allowed (no remote URLs, so the server can never be
    used as an SSRF proxy). Text and image sizes are bounded.
    """
    if not isinstance(raw, list) or not raw:
        raise MessageError("messages_invalid", "messages must be a non-empty list.")
    if len(raw) > MAX_MESSAGES:
        raise MessageError("too_many_messages", f"At most {MAX_MESSAGES} messages are allowed.")

    out: list[dict[str, Any]] = []
    images = 0
    total_text = 0
    saw_user = False

    for index, item in enumerate(raw):
        if not isinstance(item, dict):
            raise MessageError("message_invalid", "Each message must be an object.")
        role = item.get("role")
        if role not in ("system", "user", "assistant"):
            raise MessageError("role_invalid", "Invalid message role.")
        if role == "system" and index != 0:
            raise MessageError("system_position", "A system message is only allowed first.")
        content = item.get("content")

        if isinstance(content, str):
            limit = MAX_SYSTEM_CHARS if role == "system" else MAX_TEXT_CHARS
            if len(content) > limit:
                raise MessageError("message_too_long", "Message text is too long.")
            total_text += len(content)
            out.append({"role": role, "content": content})
        elif isinstance(content, list):
            parts: list[dict[str, Any]] = []
            for part in content:
                if not isinstance(part, dict):
                    raise MessageError("content_invalid", "Invalid message content part.")
                ptype = part.get("type")
                if ptype == "text":
                    text = part.get("text")
                    if not isinstance(text, str) or len(text) > MAX_TEXT_CHARS:
                        raise MessageError("message_too_long", "Message text is invalid or too long.")
                    total_text += len(text)
                    parts.append({"type": "text", "text": text})
                elif ptype == "image_url":
                    image = part.get("image_url")
                    if isinstance(image, dict):
                        url = image.get("url")
                    else:
                        url = image
                    if not isinstance(url, str) or len(url) > MAX_IMAGE_DATA_CHARS:
                        raise MessageError("image_invalid", "Image data is missing or too large.")
                    if not DATA_IMAGE_RE.match(url):
                        raise MessageError(
                            "image_invalid",
                            "Images must be data URLs (data:image/png|jpeg|webp;base64,...).",
                        )
                    images += 1
                    if images > MAX_IMAGES:
                        raise MessageError("too_many_images", f"At most {MAX_IMAGES} images are allowed.")
                    parts.append({"type": "image_url", "image_url": {"url": url}})
                else:
                    raise MessageError("content_invalid", "Unsupported content part type.")
            if not parts:
                raise MessageError("content_invalid", "Message content cannot be empty.")
            if role == "system":
                # System messages are plain text only.
                if any(p["type"] != "text" for p in parts):
                    raise MessageError("content_invalid", "System messages must be text.")
                out.append({"role": role, "content": "".join(p["text"] for p in parts)})
            else:
                out.append({"role": role, "content": parts})
        else:
            raise MessageError("content_invalid", "Message content must be a string or a list.")

        if role == "user":
            saw_user = True

    if not saw_user:
        raise MessageError("messages_invalid", "At least one user message is required.")
    if total_text == 0 and images == 0:
        raise MessageError("content_invalid", "Message content cannot be empty.")
    if total_text > 100_000:
        raise MessageError("message_too_long", "Conversation is too long.")
    return out


def trim_history(messages: list[dict[str, Any]], max_messages: int | None) -> list[dict[str, Any]]:
    """Keep the system prompt and only the most recent turns for low token usage.

    ``max_messages`` counts non-system messages. The trimmed conversation always
    starts with a user message so every OpenAI-compatible upstream accepts it.
    """
    if not isinstance(max_messages, int) or max_messages <= 0 or len(messages) <= max_messages:
        return list(messages)
    system: list[dict[str, Any]] = []
    rest = list(messages)
    if rest and rest[0].get("role") == "system":
        system = [rest[0]]
        rest = rest[1:]
    if len(rest) > max_messages:
        rest = rest[-max_messages:]
    while rest and rest[0].get("role") != "user":
        rest = rest[1:]
    if not rest:
        users = [m for m in messages if m.get("role") == "user"]
        if users:
            rest = [users[-1]]
    return system + rest


def valid_upstream_url(base: str) -> bool:
    try:
        parsed = urlparse(base)
        return parsed.scheme in ("http", "https") and bool(parsed.hostname)
    except Exception:
        return False


def open_upstream(
    cfg: dict[str, str],
    messages: list[dict[str, Any]],
    stream: bool = True,
    max_tokens: int | None = None,
) -> tuple[http.client.HTTPConnection, http.client.HTTPResponse]:
    """Open a chat-completions request and return ``(connection, response)``.

    The caller is responsible for closing the connection. When ``max_tokens`` is
    provided it is sent so per-plan output limits are enforced upstream.
    """
    base = (cfg.get("base_url") or "").strip().rstrip("/")
    if not valid_upstream_url(base):
        raise RuntimeError("invalid_upstream_url")
    parsed = urlparse(base + "/chat/completions")
    cls = http.client.HTTPSConnection if parsed.scheme == "https" else http.client.HTTPConnection
    conn = cls(parsed.hostname, parsed.port or (443 if parsed.scheme == "https" else 80), timeout=240)
    target = parsed.path + (("?" + parsed.query) if parsed.query else "")
    payload: dict[str, Any] = {"model": cfg.get("model") or "", "messages": messages, "stream": bool(stream)}
    if max_tokens is not None and int(max_tokens) > 0:
        payload["max_tokens"] = int(max_tokens)
    headers = {
        "Content-Type": "application/json",
        "Accept": "text/event-stream" if stream else "application/json",
        "Authorization": "Bearer " + (cfg.get("api_key") or ""),
        "User-Agent": "Chashm-Server/2.1",
    }
    try:
        conn.request("POST", target, body=json.dumps(payload, ensure_ascii=False).encode("utf-8"), headers=headers)
        resp = conn.getresponse()
    except Exception:
        try:
            conn.close()
        except Exception:
            pass
        raise
    return conn, resp


def _json_request(
    base: str,
    method: str,
    path: str,
    api_key: str,
    payload: dict[str, Any] | None = None,
    timeout: float = 25,
) -> tuple[int, str]:
    """Small JSON request helper used by admin diagnostics (no streaming)."""
    base = (base or "").strip().rstrip("/")
    if not valid_upstream_url(base):
        raise RuntimeError("invalid_upstream_url")
    parsed = urlparse(base + path)
    cls = http.client.HTTPSConnection if parsed.scheme == "https" else http.client.HTTPConnection
    conn = cls(parsed.hostname, parsed.port or (443 if parsed.scheme == "https" else 80), timeout=timeout)
    target = parsed.path + (("?" + parsed.query) if parsed.query else "")
    headers = {
        "Accept": "application/json",
        "Authorization": "Bearer " + (api_key or ""),
        "User-Agent": "Chashm-Server/2.1",
    }
    body = None
    if payload is not None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    try:
        conn.request(method, target, body=body, headers=headers)
        resp = conn.getresponse()
        raw = resp.read().decode("utf-8", "replace")
        return resp.status, raw
    finally:
        try:
            conn.close()
        except Exception:
            pass


def list_upstream_models(cfg: dict[str, Any], timeout: float = 25) -> list[str]:
    """Fetch available model ids from an OpenAI-compatible ``GET /models``."""
    status, raw = _json_request(
        cfg.get("base_url") or "", "GET", "/models", cfg.get("api_key") or "", timeout=timeout
    )
    if status < 200 or status >= 300:
        raise RuntimeError(f"upstream HTTP {status}: {error_detail(raw)}")
    try:
        parsed = json.loads(raw)
    except Exception:
        raise RuntimeError("upstream returned invalid JSON")
    items = parsed.get("data") if isinstance(parsed, dict) else parsed
    if not isinstance(items, list):
        raise RuntimeError("upstream returned an unexpected model list")
    models: list[str] = []
    for item in items:
        model_id = item.get("id") if isinstance(item, dict) else (item if isinstance(item, str) else None)
        if isinstance(model_id, str) and model_id.strip() and model_id.strip() not in models:
            models.append(model_id.strip())
    return models[:500]


def probe_upstream(cfg: dict[str, Any], timeout: float = 30) -> dict[str, Any]:
    """Send a one-token test request and report whether the upstream accepts it."""
    started = time.monotonic()
    payload = {
        "model": cfg.get("model") or "",
        "messages": [{"role": "user", "content": "ping"}],
        "stream": False,
        "max_tokens": 1,
    }
    try:
        status, raw = _json_request(
            cfg.get("base_url") or "", "POST", "/chat/completions", cfg.get("api_key") or "",
            payload=payload, timeout=timeout,
        )
    except Exception as exc:
        return {
            "ok": False, "status": 0, "model": payload["model"],
            "latency_ms": int((time.monotonic() - started) * 1000),
            "error": str(exc)[:300],
        }
    latency = int((time.monotonic() - started) * 1000)
    if 200 <= status < 300:
        try:
            parsed = json.loads(raw)
        except Exception:
            parsed = None
        if isinstance(parsed, dict) and parsed.get("error"):
            return {"ok": False, "status": status, "model": payload["model"],
                    "latency_ms": latency, "error": error_detail(raw)}
        return {"ok": True, "status": status, "model": payload["model"], "latency_ms": latency}
    return {
        "ok": False, "status": status, "model": payload["model"], "latency_ms": latency,
        "error": error_detail(raw),
    }


IMAGE_UNSUPPORTED_MESSAGE = (
    "این مدل ورودی تصویر را پشتیبانی نمی‌کند. لطفاً تصویر را حذف کنید یا از مدل/پلن دارای پشتیبانی تصویر استفاده کنید. "
    "(This model does not support image input.)"
)


def is_image_unsupported_error(text: str) -> bool:
    """True when an upstream/model message indicates image input is not supported."""
    low = str(text or "").lower()
    if not low:
        return False
    markers = (
        "does not support image",
        "image input",
        "cannot read image",
        "can't read image",
        "cant read image",
        "image inputs are not supported",
        "images are not supported",
        "vision is not supported",
        "does not support vision",
        "model does not support images",
        "multimodal is not supported",
        "does not support multimodal",
    )
    return any(m in low for m in markers)


def error_detail(raw: str) -> str:
    detail = raw
    try:
        parsed = json.loads(raw)
        err = parsed.get("error") if isinstance(parsed, dict) else None
        if isinstance(err, dict):
            detail = err.get("message") or raw
        elif err:
            detail = str(err)
    except Exception:
        pass
    text = str(detail)
    if is_image_unsupported_error(text):
        return IMAGE_UNSUPPORTED_MESSAGE
    return text[:400]

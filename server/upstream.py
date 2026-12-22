"""Validation helpers and a thin HTTP client for an OpenAI-compatible upstream."""
from __future__ import annotations

import http.client
import json
import re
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


def valid_upstream_url(base: str) -> bool:
    try:
        parsed = urlparse(base)
        return parsed.scheme in ("http", "https") and bool(parsed.hostname)
    except Exception:
        return False


def open_upstream(
    cfg: dict[str, str], messages: list[dict[str, Any]], stream: bool = True
) -> tuple[http.client.HTTPConnection, http.client.HTTPResponse]:
    """Open a chat-completions request and return ``(connection, response)``.

    The caller is responsible for closing the connection.
    """
    base = (cfg.get("base_url") or "").strip().rstrip("/")
    if not valid_upstream_url(base):
        raise RuntimeError("invalid_upstream_url")
    parsed = urlparse(base + "/chat/completions")
    cls = http.client.HTTPSConnection if parsed.scheme == "https" else http.client.HTTPConnection
    conn = cls(parsed.hostname, parsed.port or (443 if parsed.scheme == "https" else 80), timeout=240)
    target = parsed.path + (("?" + parsed.query) if parsed.query else "")
    payload = {"model": cfg.get("model") or "", "messages": messages, "stream": bool(stream)}
    headers = {
        "Content-Type": "application/json",
        "Accept": "text/event-stream" if stream else "application/json",
        "Authorization": "Bearer " + (cfg.get("api_key") or ""),
        "User-Agent": "Chashm-Server/2.0",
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
    return str(detail)[:400]

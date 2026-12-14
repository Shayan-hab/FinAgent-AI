"""Mask secrets and unnecessary PII before logging or exporting."""

from __future__ import annotations

import re
from typing import Any

_SECRET_KEYS = {
    "password",
    "token",
    "access_token",
    "refresh_token",
    "api_key",
    "authorization",
    "secret",
    "jwt",
    "private_key",
}

_CNIC_RE = re.compile(r"\b\d{5}-\d{7}-\d\b|\b\d{13}\b")
_PHONE_RE = re.compile(r"\b(?:\+92|0)?3\d{9}\b")
_EMAIL_RE = re.compile(r"\b([A-Za-z0-9._%+-]+)@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")
_IBAN_RE = re.compile(r"\bPK\d{2}[A-Z0-9]{4}\d{16}\b", re.IGNORECASE)
_BEARER_RE = re.compile(r"(Bearer\s+)[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE)


def mask_cnic(value: str) -> str:
    digits = re.sub(r"\D", "", value)
    if len(digits) < 5:
        return "***"
    return f"{digits[:5]}-*******-*"


def mask_phone(value: str) -> str:
    digits = re.sub(r"\D", "", value)
    if len(digits) < 4:
        return "***"
    return f"{'*' * max(0, len(digits) - 4)}{digits[-4:]}"


def mask_email(value: str) -> str:
    if "@" not in value:
        return "***"
    local, _, domain = value.partition("@")
    keep = local[:1] if local else "*"
    return f"{keep}***@{domain}"


def mask_account_ref(value: str) -> str:
    cleaned = value.strip()
    if len(cleaned) <= 4:
        return "****"
    return f"{cleaned[:4]}…{cleaned[-4:]}"


def mask_ip(value: str) -> str:
    parts = value.split(".")
    if len(parts) == 4:
        return f"{parts[0]}.{parts[1]}.*.*"
    if ":" in value:
        return value.split(":")[0] + ":*"
    return "***"


def mask_text(value: str) -> str:
    """Mask common PII patterns inside free text."""
    out = _BEARER_RE.sub(r"\1***", value)
    out = _CNIC_RE.sub(lambda m: mask_cnic(m.group(0)), out)
    out = _PHONE_RE.sub(lambda m: mask_phone(m.group(0)), out)
    out = _EMAIL_RE.sub(lambda m: mask_email(m.group(0)), out)
    out = _IBAN_RE.sub(lambda m: mask_account_ref(m.group(0)), out)
    return out


def mask_value(key: str, value: Any) -> Any:
    lowered = key.lower()
    if any(s in lowered for s in _SECRET_KEYS):
        return "***"
    if not isinstance(value, str):
        return value
    if "cnic" in lowered or "national_id" in lowered:
        return mask_cnic(value)
    if "phone" in lowered or "mobile" in lowered:
        return mask_phone(value)
    if "email" in lowered:
        return mask_email(value)
    if "account" in lowered or "iban" in lowered or "beneficiary" in lowered:
        return mask_account_ref(value)
    if lowered in {"source_ip", "ip", "ip_address"} or lowered.endswith("_ip"):
        return mask_ip(value)
    return mask_text(value)


def mask_mapping(data: dict[str, Any] | None, *, depth: int = 0) -> dict[str, Any]:
    if not data:
        return {}
    if depth > 6:
        return {"_truncated": True}
    out: dict[str, Any] = {}
    for key, value in data.items():
        if isinstance(value, dict):
            out[key] = mask_mapping(value, depth=depth + 1)
        elif isinstance(value, list):
            out[key] = [
                mask_mapping(v, depth=depth + 1)
                if isinstance(v, dict)
                else mask_value(key, v)
                for v in value[:50]
            ]
        else:
            out[key] = mask_value(key, value)
    return out

from __future__ import annotations

import hashlib


def deterministic_key(value: str, prefix: str = "") -> str:
    digest = hashlib.sha256(value.encode("utf-8")).hexdigest()[:16]
    if prefix:
        return f"{prefix}_{digest}"
    return digest

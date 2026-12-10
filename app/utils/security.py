from typing import Iterable


def validate_text_field(value: str, field_name: str) -> str:
    cleaned = (value or "").strip()
    if not cleaned:
        raise ValueError(f"{field_name} is required.")
    return cleaned


def contains_file_signature(content: bytes) -> bool:
    return content.startswith(b"%PDF-")


def validate_origins(origins: Iterable[str]) -> list[str]:
    return [origin for origin in origins if origin.startswith(("http://", "https://"))]


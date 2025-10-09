#!/usr/bin/env python3
"""
API-safe JSON utilities to prevent 400 errors
Addresses: Unicode corruption, special chars, payload size limits
"""
import json, os, tempfile, shutil, unicodedata
from pathlib import Path
from typing import Any, Dict

# API payload limits (conservative)
MAX_JSON_SIZE_BYTES = 50_000  # 50KB limit for safety
MAX_STRING_LENGTH = 5_000     # Max length for any string field

def sanitize_unicode(text: str) -> str:
    """
    Sanitize unicode to prevent corruption and API errors
    - Remove invalid unicode characters
    - Convert special chars to ASCII equivalents
    - Normalize to NFC form
    """
    # Normalize to NFC (canonical composition)
    text = unicodedata.normalize('NFC', text)

    # Replace common problematic characters
    replacements = {
        '²': '2',
        '³': '3',
        '₀': '0',
        '₁': '1',
        '₂': '2',
        '₃': '3',
        '–': '-',
        '—': '-',
        ''': "'",
        ''': "'",
        '"': '"',
        '"': '"',
        '…': '...',
    }

    for old, new in replacements.items():
        text = text.replace(old, new)

    # Remove any remaining non-ASCII that could cause issues
    # But keep basic punctuation and symbols
    safe_chars = []
    for char in text:
        if ord(char) < 128:  # ASCII range
            safe_chars.append(char)
        elif unicodedata.category(char)[0] in ('L', 'N'):  # Letters/Numbers
            # Try to get ASCII equivalent
            try:
                ascii_char = unicodedata.normalize('NFKD', char).encode('ascii', 'ignore').decode('ascii')
                if ascii_char:
                    safe_chars.append(ascii_char)
                else:
                    safe_chars.append('?')
            except:
                safe_chars.append('?')
        else:
            safe_chars.append(' ')  # Replace other chars with space

    return ''.join(safe_chars).strip()

def sanitize_dict(data: Dict[str, Any], max_string_len: int = MAX_STRING_LENGTH) -> Dict[str, Any]:
    """
    Recursively sanitize all strings in a dictionary
    - Sanitize unicode
    - Truncate long strings
    - Remove invalid values
    """
    sanitized = {}

    for key, value in data.items():
        # Sanitize key
        safe_key = sanitize_unicode(str(key))[:100]  # Keys should be short

        # Sanitize value based on type
        if isinstance(value, str):
            safe_value = sanitize_unicode(value)
            if len(safe_value) > max_string_len:
                safe_value = safe_value[:max_string_len] + "... [truncated]"
            sanitized[safe_key] = safe_value
        elif isinstance(value, dict):
            sanitized[safe_key] = sanitize_dict(value, max_string_len)
        elif isinstance(value, list):
            sanitized[safe_key] = [
                sanitize_dict(item, max_string_len) if isinstance(item, dict)
                else sanitize_unicode(str(item))[:max_string_len] if isinstance(item, str)
                else item
                for item in value
            ]
        elif isinstance(value, (int, float, bool, type(None))):
            sanitized[safe_key] = value
        else:
            # Convert unknown types to sanitized strings
            sanitized[safe_key] = sanitize_unicode(str(value))[:max_string_len]

    return sanitized

def api_safe_json_write(path: Path, data: dict, max_size_bytes: int = MAX_JSON_SIZE_BYTES):
    """
    Write JSON atomically with API safety guarantees
    - Sanitize all unicode
    - Check payload size
    - Atomic write with temp file

    Raises:
        ValueError: If payload exceeds max size after sanitization
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    # Sanitize data
    safe_data = sanitize_dict(data)

    # Check size before writing
    json_str = json.dumps(safe_data, indent=2, ensure_ascii=True)  # ensure_ascii=True for safety
    size_bytes = len(json_str.encode('utf-8'))

    if size_bytes > max_size_bytes:
        raise ValueError(
            f"JSON payload too large: {size_bytes} bytes (max: {max_size_bytes}). "
            f"Consider reducing data or increasing max_size_bytes parameter."
        )

    # Atomic write
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tmp_", suffix=".json")
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            f.write(json_str)
            f.flush()
            os.fsync(f.fileno())
        shutil.move(tmp, path)
    except:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise

def api_safe_json_append(path: Path, data: dict):
    """
    Append to JSONL atomically with API safety
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    # Sanitize and ensure single line
    safe_data = sanitize_dict(data)
    json_str = json.dumps(safe_data, ensure_ascii=True)  # Single line, ASCII only

    with open(path, 'a', encoding='utf-8') as f:
        f.write(json_str + "\n")
        f.flush()
        os.fsync(f.fileno())

# Compatibility aliases
atomic_write_json = api_safe_json_write
atomic_append_jsonl = api_safe_json_append

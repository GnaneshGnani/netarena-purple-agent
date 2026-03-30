from __future__ import annotations

import json
import re


def extract_first_json_object(text: str) -> str | None:
    start = text.find("{")
    if start < 0:
        return None
    depth = 0
    for i in range(start, len(text)):
        c = text[i]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return text[start : i + 1]
    return None


def validate_route_output(text: str) -> tuple[bool, str | None]:
    raw = extract_first_json_object(text)
    if not raw:
        return False, None
    try:
        obj = json.loads(raw)
    except json.JSONDecodeError:
        return False, None
    if not isinstance(obj, dict):
        return False, None
    m, cmd = obj.get("machine"), obj.get("command")
    if not isinstance(m, str) or not isinstance(cmd, str) or not m.strip() or not cmd.strip():
        return False, None
    return True, json.dumps({"machine": m.strip(), "command": cmd.strip()})


def extract_python_fence(text: str) -> str | None:
    m = re.search(r"```python\s*([\s\S]*?)```", text, re.IGNORECASE)
    if m:
        return m.group(1).strip()
    return None


def validate_malt_output(text: str) -> bool:
    inner = extract_python_fence(text)
    if not inner:
        return False
    return "def process_graph" in inner

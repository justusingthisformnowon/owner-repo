import os
from pathlib import Path


def read_env_file(path):
    values = {}
    if not path.exists():
        return values
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        if key:
            values[key] = value
    return values


def load_settings(path=None):
    if path is None:
        path = Path(__file__).resolve().parent / ".env"
    values = dict(os.environ)
    for key, value in read_env_file(path).items():
        values.setdefault(key, value)
    return values

import json
import os
from pathlib import Path


DATA_DIR = Path(os.getenv("DATA_DIR", "./data"))


def _ensure_dir(path: Path):
    path.mkdir(parents=True, exist_ok=True)


def _user_dir(user_id: str) -> Path:
    path = DATA_DIR / user_id
    _ensure_dir(path)
    return path


# --- Generic read/write helpers ---

def read_json(path: Path) -> dict | list:
    if not path.exists():
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def write_json(path: Path, data: dict | list):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


# --- User storage ---

def load_all_users() -> dict:
    path = DATA_DIR / "users.json"
    return read_json(path)


def save_all_users(users: dict):
    path = DATA_DIR / "users.json"
    _ensure_dir(DATA_DIR)
    write_json(path, users)


# --- Session storage ---

def load_sessions(user_id: str) -> dict:
    path = _user_dir(user_id) / "sessions.json"
    return read_json(path)


def save_sessions(user_id: str, sessions: dict):
    path = _user_dir(user_id) / "sessions.json"
    write_json(path, sessions)


# --- Message storage ---

def load_messages(user_id: str, session_id: str) -> list:
    path = _user_dir(user_id) / f"messages_{session_id}.json"
    data = read_json(path)
    return data if isinstance(data, list) else []


def save_messages(user_id: str, session_id: str, messages: list):
    path = _user_dir(user_id) / f"messages_{session_id}.json"
    write_json(path, messages)


def delete_messages(user_id: str, session_id: str):
    path = _user_dir(user_id) / f"messages_{session_id}.json"
    if path.exists():
        path.unlink()


# --- Explicit memory storage ---

def load_explicit_memory(user_id: str) -> list:
    path = _user_dir(user_id) / "explicit_memory.json"
    data = read_json(path)
    return data if isinstance(data, list) else []


def save_explicit_memory(user_id: str, memories: list):
    path = _user_dir(user_id) / "explicit_memory.json"
    write_json(path, memories)


# --- Derived memory storage ---

def load_derived_memory(user_id: str) -> list:
    path = _user_dir(user_id) / "derived_memory.json"
    data = read_json(path)
    return data if isinstance(data, list) else []


def save_derived_memory(user_id: str, derived: list):
    path = _user_dir(user_id) / "derived_memory.json"
    write_json(path, derived)


# --- Storage size calculation ---

def get_user_storage_bytes(user_id: str) -> int:
    user_path = _user_dir(user_id)
    total = 0
    for f in user_path.iterdir():
        if f.is_file():
            total += f.stat().st_size
    return total

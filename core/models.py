from dataclasses import dataclass, field
from typing import Optional
import uuid
import time


def new_id() -> str:
    return str(uuid.uuid4())


def now() -> float:
    return time.time()


@dataclass
class User:
    name: str
    provider_type: str = "openai"
    encrypted_api_key: str = ""
    storage_limit_mb: int = 500
    id: str = field(default_factory=new_id)
    created_at: float = field(default_factory=now)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "provider_type": self.provider_type,
            "encrypted_api_key": self.encrypted_api_key,
            "storage_limit_mb": self.storage_limit_mb,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "User":
        return cls(
            id=data["id"],
            name=data["name"],
            provider_type=data["provider_type"],
            encrypted_api_key=data["encrypted_api_key"],
            storage_limit_mb=data["storage_limit_mb"],
            created_at=data["created_at"],
        )


@dataclass
class Session:
    user_id: str
    title: str = "New Session"
    id: str = field(default_factory=new_id)
    created_at: float = field(default_factory=now)
    last_active_at: float = field(default_factory=now)
    total_size_bytes: int = 0

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "title": self.title,
            "created_at": self.created_at,
            "last_active_at": self.last_active_at,
            "total_size_bytes": self.total_size_bytes,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Session":
        return cls(
            id=data["id"],
            user_id=data["user_id"],
            title=data["title"],
            created_at=data["created_at"],
            last_active_at=data["last_active_at"],
            total_size_bytes=data["total_size_bytes"],
        )


@dataclass
class Message:
    session_id: str
    role: str  # "user", "assistant", "tool"
    content: str
    id: str = field(default_factory=new_id)
    timestamp: float = field(default_factory=now)
    size_bytes: int = 0

    def __post_init__(self):
        if self.size_bytes == 0:
            self.size_bytes = len(self.content.encode("utf-8"))

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "session_id": self.session_id,
            "role": self.role,
            "content": self.content,
            "timestamp": self.timestamp,
            "size_bytes": self.size_bytes,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Message":
        return cls(
            id=data["id"],
            session_id=data["session_id"],
            role=data["role"],
            content=data["content"],
            timestamp=data["timestamp"],
            size_bytes=data["size_bytes"],
        )


@dataclass
class ExplicitMemory:
    user_id: str
    content: str
    category: str = "general"
    locked: bool = True  # never auto-deleted
    id: str = field(default_factory=new_id)
    created_at: float = field(default_factory=now)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "content": self.content,
            "category": self.category,
            "locked": self.locked,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ExplicitMemory":
        return cls(
            id=data["id"],
            user_id=data["user_id"],
            content=data["content"],
            category=data["category"],
            locked=data["locked"],
            created_at=data["created_at"],
        )


@dataclass
class DerivedMemory:
    user_id: str
    summary: str
    source_sessions: list = field(default_factory=list)
    id: str = field(default_factory=new_id)
    created_at: float = field(default_factory=now)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "summary": self.summary,
            "source_sessions": self.source_sessions,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "DerivedMemory":
        return cls(
            id=data["id"],
            user_id=data["user_id"],
            summary=data["summary"],
            source_sessions=data["source_sessions"],
            created_at=data["created_at"],
        )

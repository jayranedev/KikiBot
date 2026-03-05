import time
from core.models import User, Session, Message, ExplicitMemory, DerivedMemory
from infrastructure import storage

# How many recent messages to include in every LLM prompt
RECENT_MESSAGE_LIMIT = 20


class MemoryService:
    """
    Manages all memory for a user.

    Responsibilities:
    - Session lifecycle (create, list, delete)
    - Message persistence (save, retrieve)
    - Explicit memory (user-locked facts — never auto-deleted)
    - Derived memory (AI-generated summaries of old sessions)
    - Memory policy enforcement (storage quota)

    It does NOT know about LLM providers or tools.
    """

    def __init__(self, user: User):
        self.user = user
        self._sessions: dict[str, dict] = storage.load_sessions(user.id)
        self._explicit: list[dict] = storage.load_explicit_memory(user.id)
        self._derived: list[dict] = storage.load_derived_memory(user.id)

    def _persist_sessions(self):
        storage.save_sessions(self.user.id, self._sessions)

    def _persist_explicit(self):
        storage.save_explicit_memory(self.user.id, self._explicit)

    def _persist_derived(self):
        storage.save_derived_memory(self.user.id, self._derived)

    # -------------------------
    # Session management
    # -------------------------

    def create_session(self, title: str = "New Session") -> Session:
        session = Session(user_id=self.user.id, title=title)
        self._sessions[session.id] = session.to_dict()
        self._persist_sessions()
        return session

    def get_session(self, session_id: str) -> Session | None:
        data = self._sessions.get(session_id)
        return Session.from_dict(data) if data else None

    def list_sessions(self) -> list[Session]:
        sessions = [Session.from_dict(d) for d in self._sessions.values()]
        return sorted(sessions, key=lambda s: s.last_active_at, reverse=True)

    def delete_session(self, session_id: str):
        """Delete a session and all its raw messages."""
        if session_id in self._sessions:
            del self._sessions[session_id]
            self._persist_sessions()
        storage.delete_messages(self.user.id, session_id)

    def touch_session(self, session: Session):
        """Update last_active_at timestamp."""
        session.last_active_at = time.time()
        self._sessions[session.id] = session.to_dict()
        self._persist_sessions()

    # -------------------------
    # Message management
    # -------------------------

    def save_message(self, session: Session, role: str, content: str) -> Message:
        msg = Message(session_id=session.id, role=role, content=content)
        messages = storage.load_messages(self.user.id, session.id)
        messages.append(msg.to_dict())
        storage.save_messages(self.user.id, session.id, messages)

        # Update session size
        session.total_size_bytes += msg.size_bytes
        self._sessions[session.id] = session.to_dict()
        self._persist_sessions()

        return msg

    def get_recent_messages(self, session: Session, limit: int = RECENT_MESSAGE_LIMIT) -> list[Message]:
        raw = storage.load_messages(self.user.id, session.id)
        recent = raw[-limit:]
        return [Message.from_dict(d) for d in recent]

    # -------------------------
    # Explicit memory (user-locked facts)
    # -------------------------

    def save_explicit_memory(self, content: str, category: str = "general") -> ExplicitMemory:
        mem = ExplicitMemory(user_id=self.user.id, content=content, category=category)
        self._explicit.append(mem.to_dict())
        self._persist_explicit()
        return mem

    def list_explicit_memories(self) -> list[ExplicitMemory]:
        return [ExplicitMemory.from_dict(d) for d in self._explicit]

    def delete_explicit_memory(self, memory_id: str) -> bool:
        before = len(self._explicit)
        self._explicit = [d for d in self._explicit if d["id"] != memory_id]
        if len(self._explicit) < before:
            self._persist_explicit()
            return True
        return False

    # -------------------------
    # Derived memory (AI summaries)
    # -------------------------

    def save_derived_memory(self, summary: str, source_sessions: list[str]) -> DerivedMemory:
        mem = DerivedMemory(
            user_id=self.user.id,
            summary=summary,
            source_sessions=source_sessions,
        )
        self._derived.append(mem.to_dict())
        self._persist_derived()
        return mem

    def list_derived_memories(self) -> list[DerivedMemory]:
        return [DerivedMemory.from_dict(d) for d in self._derived]

    # -------------------------
    # Context retrieval for agent
    # -------------------------

    def build_context(self, session: Session) -> dict:
        """
        Assemble the full context the Agent Core needs to build its prompt.

        Returns a dict with:
        - recent_messages: last N messages from active session
        - explicit_memories: all user-locked facts
        - derived_summaries: AI summaries of old sessions
        """
        return {
            "recent_messages": self.get_recent_messages(session),
            "explicit_memories": self.list_explicit_memories(),
            "derived_summaries": self.list_derived_memories(),
        }

    # -------------------------
    # Memory policy engine
    # -------------------------

    def enforce_policy(self):
        """
        Check if user is over their storage quota.
        If so, delete the oldest conversation sessions (never explicit memory).
        """
        limit_bytes = self.user.storage_limit_mb * 1024 * 1024
        current_bytes = storage.get_user_storage_bytes(self.user.id)

        if current_bytes <= limit_bytes:
            return

        # Sort sessions oldest first
        sessions_sorted = sorted(
            [Session.from_dict(d) for d in self._sessions.values()],
            key=lambda s: s.last_active_at,
        )

        for session in sessions_sorted:
            if current_bytes <= limit_bytes:
                break
            freed = session.total_size_bytes
            self.delete_session(session.id)
            current_bytes -= freed

    def get_storage_info(self) -> dict:
        used_bytes = storage.get_user_storage_bytes(self.user.id)
        limit_bytes = self.user.storage_limit_mb * 1024 * 1024
        return {
            "used_mb": round(used_bytes / (1024 * 1024), 2),
            "limit_mb": self.user.storage_limit_mb,
            "used_bytes": used_bytes,
        }

from core.models import User
from infrastructure import storage, encryption


class IdentityService:
    """
    Manages user accounts.

    Responsibilities:
    - Create users
    - Load users by name or id
    - Store/retrieve encrypted API keys
    - Update user settings (storage limit, provider)

    It does NOT know about sessions, memory, or tools.
    Clean single responsibility.
    """

    def __init__(self):
        self._users: dict[str, dict] = storage.load_all_users()

    def _persist(self):
        storage.save_all_users(self._users)

    # --- User creation ---

    def create_user(self, name: str, provider_type: str, raw_api_key: str) -> User:
        user = User(
            name=name,
            provider_type=provider_type,
            encrypted_api_key=encryption.encrypt(raw_api_key),
        )
        self._users[user.id] = user.to_dict()
        self._persist()
        return user

    # --- Lookup ---

    def get_user_by_id(self, user_id: str) -> User | None:
        data = self._users.get(user_id)
        if data:
            return User.from_dict(data)
        return None

    def get_user_by_name(self, name: str) -> User | None:
        for data in self._users.values():
            if data["name"].lower() == name.lower():
                return User.from_dict(data)
        return None

    def list_users(self) -> list[User]:
        return [User.from_dict(d) for d in self._users.values()]

    # --- API key ---

    def get_decrypted_api_key(self, user: User) -> str:
        return encryption.decrypt(user.encrypted_api_key)

    def update_api_key(self, user: User, raw_api_key: str):
        user.encrypted_api_key = encryption.encrypt(raw_api_key)
        self._users[user.id] = user.to_dict()
        self._persist()

    # --- Settings ---

    def set_storage_limit(self, user: User, limit_mb: int):
        user.storage_limit_mb = limit_mb
        self._users[user.id] = user.to_dict()
        self._persist()

    def set_provider(self, user: User, provider_type: str):
        user.provider_type = provider_type
        self._users[user.id] = user.to_dict()
        self._persist()

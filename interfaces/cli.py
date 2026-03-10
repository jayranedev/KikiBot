import asyncio
import getpass
from core.agent import AgentCore
from core.models import User, Session
from core.tool_registry import ToolRegistry
from providers.openai_provider import OpenAIProvider
from services.identity_service import IdentityService
from services.memory_service import MemoryService
from tools.system_tools import GetTimeTool, GetDateTool


SEPARATOR = "-" * 50


def build_tool_registry() -> ToolRegistry:
    registry = ToolRegistry()
    registry.register(GetTimeTool())
    registry.register(GetDateTool())
    return registry


def setup_user(identity: IdentityService) -> User:
    """
    First-run setup or login flow.
    If only one user exists, auto-selects them.
    """
    users = identity.list_users()

    if not users:
        print("\nNo users found. Let's set you up.")
        name = input("Your name: ").strip()
        print("\nChoose your LLM provider:")
        print("  1. OpenAI (default)")
        choice = input("Enter number [1]: ").strip() or "1"
        provider_type = "openai"

        api_key = getpass.getpass(f"Enter your {provider_type.upper()} API key: ").strip()
        user = identity.create_user(name, provider_type, api_key)
        print(f"\nWelcome, {user.name}. Your profile has been saved.\n")
        return user

    if len(users) == 1:
        print(f"\nWelcome back, {users[0].name}.\n")
        return users[0]

    print("\nSelect user:")
    for i, u in enumerate(users, 1):
        print(f"  {i}. {u.name}")
    idx = int(input("Enter number: ").strip()) - 1
    return users[idx]


def setup_session(memory: MemoryService) -> Session:
    """
    Session selection or creation.
    """
    sessions = memory.list_sessions()

    if not sessions:
        return memory.create_session("Session 1")

    print("\nSessions:")
    for i, s in enumerate(sessions, 1):
        print(f"  {i}. {s.title}")
    print(f"  {len(sessions) + 1}. Start new session")
    choice = input("Select [1]: ").strip() or "1"
    idx = int(choice) - 1

    if idx == len(sessions):
        title = input("Session title: ").strip() or "New Session"
        return memory.create_session(title)

    return sessions[idx]


def build_provider(user: User, identity: IdentityService) -> OpenAIProvider:
    api_key = identity.get_decrypted_api_key(user)
    return OpenAIProvider(api_key=api_key)


def print_commands():
    print(f"\n{SEPARATOR}")
    print("Commands: /sessions  /memory  /forget  /exit  /storage")
    print(SEPARATOR)


async def handle_command(cmd: str, memory: MemoryService, session: Session) -> bool:
    """
    Handle slash commands. Returns True if the loop should continue.
    """
    if cmd == "/exit":
        return False

    if cmd == "/sessions":
        sessions = memory.list_sessions()
        print(f"\n{SEPARATOR}")
        for s in sessions:
            print(f"  [{s.id[:8]}] {s.title}")
        print(SEPARATOR)

    elif cmd == "/memory":
        memories = memory.list_explicit_memories()
        print(f"\n{SEPARATOR}")
        if memories:
            for m in memories:
                print(f"  [{m.id[:8]}] [{m.category}] {m.content}")
        else:
            print("  No saved memories yet.")
        print(SEPARATOR)

    elif cmd == "/forget":
        memories = memory.list_explicit_memories()
        print(f"\n{SEPARATOR}")
        if not memories:
            print("  No saved memories to delete.")
            print(SEPARATOR)
            return True
        for i, m in enumerate(memories, 1):
            print(f"  {i}. [{m.category}] {m.content}")
        print(SEPARATOR)
        try:
            choice = input("Enter number to delete (or press Enter to cancel): ").strip()
            if choice:
                idx = int(choice) - 1
                if 0 <= idx < len(memories):
                    deleted = memory.delete_explicit_memory(memories[idx].id)
                    if deleted:
                        print(f"  Memory deleted.")
                    else:
                        print(f"  Could not delete memory.")
                else:
                    print("  Invalid selection.")
        except ValueError:
            print("  Invalid input.")

    elif cmd == "/storage":
        info = memory.get_storage_info()
        print(f"\n{SEPARATOR}")
        print(f"  Used: {info['used_mb']} MB / {info['limit_mb']} MB")
        print(SEPARATOR)

    return True


async def run_cli():
    identity = IdentityService()
    user = setup_user(identity)

    memory = MemoryService(user)
    session = setup_session(memory)

    provider = build_provider(user, identity)
    registry = build_tool_registry()
    agent = AgentCore(
        provider=provider,
        tool_registry=registry,
        memory_service=memory,
        user=user,
    )

    print_commands()
    print(f"Active session: {session.title}\n")

    while True:
        try:
            user_input = input("You: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nGoodbye.")
            break

        if not user_input:
            continue

        if user_input.startswith("/"):
            should_continue = await handle_command(user_input, memory, session)
            if not should_continue:
                print("Goodbye.")
                break
            continue

        response = await agent.run(session, user_input)
        print(f"\nJarvis: {response}\n")

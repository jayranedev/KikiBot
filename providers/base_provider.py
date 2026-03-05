from abc import ABC, abstractmethod


class BaseProvider(ABC):
    """
    Abstract base class for all LLM providers.

    Any provider (OpenAI, Anthropic, Groq, local) must implement this interface.
    The Agent Core only knows about BaseProvider — never about specific implementations.
    This is what makes the system provider-agnostic (BYOK architecture).
    """

    @abstractmethod
    async def generate(self, messages: list[dict]) -> dict:
        """
        Send a list of messages to the LLM and return a structured response.

        Args:
            messages: List of message dicts with "role" and "content" keys.
                      Roles: "system", "user", "assistant", "tool"

        Returns:
            dict with:
                "data": parsed dict (must match agent response schema)
                "usage": token usage info (provider-specific format)
        """
        pass

    @abstractmethod
    def get_provider_name(self) -> str:
        """Return the name of this provider (e.g., 'openai', 'anthropic')."""
        pass

from abc import ABC, abstractmethod


class BaseTool(ABC):
    """
    Abstract base class for all tools.

    Every tool must declare:
    - name: unique identifier used by the LLM to request the tool
    - description: what the tool does (injected into the LLM prompt)
    - parameters_schema: JSON-schema-style dict describing expected parameters
    - tier: 1 (core/always-on), 2 (contextual), 3 (heavy/on-demand)
    - keywords: list of words that trigger injection of this tool (Tier 2 only)

    Tools are executed by the Agent Core — never by the LLM directly.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        pass

    @property
    @abstractmethod
    def parameters_schema(self) -> dict:
        pass

    @property
    def tier(self) -> int:
        """1 = core (always on), 2 = contextual, 3 = heavy (on-demand)."""
        return 1

    @property
    def keywords(self) -> list[str]:
        """Keywords that trigger injection of this tool (used for Tier 2 tools)."""
        return []

    @abstractmethod
    async def execute(self, params: dict, user_context: dict) -> str:
        """
        Execute the tool and return a plain string result.

        Args:
            params: parameters from the LLM response
            user_context: dict with user/session info if needed by the tool

        Returns:
            A plain string result to be fed back to the LLM.
        """
        pass

    def to_schema_dict(self) -> dict:
        """Returns the tool definition injected into the LLM prompt."""
        return {
            "name": self.name,
            "description": self.description,
            "parameters": self.parameters_schema,
        }

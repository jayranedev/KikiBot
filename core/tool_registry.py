from tools.base_tool import BaseTool


class ToolRegistry:
    """
    Central registry for all tools.

    Implements the 3-tier injection model:

    Tier 1 — Core: always injected into every LLM call.
    Tier 2 — Contextual: injected when user input contains matching keywords.
    Tier 3 — Heavy: only injected when explicitly requested by the user.

    The Agent Core calls get_tools_for_input() and receives only the relevant
    tools for the current message — keeping token usage low and responses focused.
    """

    def __init__(self):
        self._tools: dict[str, BaseTool] = {}

    def register(self, tool: BaseTool):
        self._tools[tool.name] = tool

    def get_tool(self, name: str) -> BaseTool | None:
        return self._tools.get(name)

    def list_all(self) -> list[BaseTool]:
        return list(self._tools.values())

    def get_core_tools(self) -> list[BaseTool]:
        """Returns Tier 1 tools — always injected."""
        return [t for t in self._tools.values() if t.tier == 1]

    def get_contextual_tools(self, user_input: str) -> list[BaseTool]:
        """
        Returns Tier 2 tools whose keywords appear in the user's input.
        Case-insensitive matching.
        """
        lower_input = user_input.lower()
        matched = []
        for tool in self._tools.values():
            if tool.tier == 2:
                if any(kw.lower() in lower_input for kw in tool.keywords):
                    matched.append(tool)
        return matched

    def get_tools_for_input(self, user_input: str) -> list[BaseTool]:
        """
        Returns the combined set of tools to inject for a given message:
        - All Tier 1 (core) tools
        - Any Tier 2 tools matching the input keywords

        Tier 3 tools are never injected automatically.
        """
        core = self.get_core_tools()
        contextual = self.get_contextual_tools(user_input)
        seen = {t.name for t in core}
        combined = list(core)
        for tool in contextual:
            if tool.name not in seen:
                combined.append(tool)
        return combined

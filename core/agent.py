import json
from core.models import User, Session
from core.tool_registry import ToolRegistry
from providers.base_provider import BaseProvider
from services.memory_service import MemoryService

# Maximum times the agent will loop (LLM → tool → LLM) before giving up
MAX_TOOL_ITERATIONS = 5

# System prompt template — instructs the LLM how to respond
SYSTEM_PROMPT_TEMPLATE = """You are {name}, a personal AI agent.

Current user: {user_name}

Your job is to assist the user with tasks, remember information, and use tools when needed.

You MUST always respond with a single valid JSON object in this exact format:
{{
  "thought": "<your internal reasoning, not shown to user>",
  "action": "<tool name OR 'none'>",
  "parameters": {{}},
  "response": "<your message to the user, empty string if using a tool>"
}}

Rules:
- If you need to use a tool, set "action" to the tool name and fill "parameters". Leave "response" empty.
- If no tool is needed, set "action" to "none" and put your answer in "response". Leave "parameters" empty.
- Never mix tool call and response in the same reply.
- Respond only in JSON. No markdown, no extra text.

Available tools:
{tools_json}

What the user has told you to remember:
{explicit_memories}

Recent conversation summary from past sessions:
{derived_summaries}
"""


class AgentCore:
    """
    The central reasoning engine.

    Responsibilities:
    - Build the full context (memory + tools) for each LLM call
    - Run the agent loop (LLM → optional tool → LLM → response)
    - Persist messages to memory after each turn
    - Trigger memory policy enforcement

    It does NOT know about:
    - Storage format (delegates to MemoryService)
    - Which LLM is used (delegates to BaseProvider)
    - How tools work internally (delegates to ToolRegistry)
    """

    def __init__(
        self,
        provider: BaseProvider,
        tool_registry: ToolRegistry,
        memory_service: MemoryService,
        user: User,
        assistant_name: str = "Jarvis",
    ):
        self.provider = provider
        self.tool_registry = tool_registry
        self.memory = memory_service
        self.user = user
        self.assistant_name = assistant_name

    def _build_system_prompt(self, user_input: str, context: dict) -> str:
        tools = self.tool_registry.get_tools_for_input(user_input)
        tools_json = json.dumps([t.to_schema_dict() for t in tools], indent=2)

        explicit = context["explicit_memories"]
        derived = context["derived_summaries"]

        explicit_text = "\n".join(
            f"- [{m.category}] {m.content}" for m in explicit
        ) or "None yet."

        derived_text = "\n".join(
            f"- {m.summary}" for m in derived
        ) or "None yet."

        return SYSTEM_PROMPT_TEMPLATE.format(
            name=self.assistant_name,
            user_name=self.user.name,
            tools_json=tools_json,
            explicit_memories=explicit_text,
            derived_summaries=derived_text,
        )

    def _build_messages(self, session: Session, system_prompt: str, user_input: str) -> list[dict]:
        """
        Construct the full message list for the LLM call.

        Structure:
          [system] [past messages...] [current user message]
        """
        messages = [{"role": "system", "content": system_prompt}]

        context = self.memory.build_context(session)
        for msg in context["recent_messages"]:
            messages.append({"role": msg.role, "content": msg.content})

        # Add the current user message (not yet saved to memory)
        messages.append({"role": "user", "content": user_input})
        return messages

    async def _call_llm(self, messages: list[dict]) -> dict:
        result = await self.provider.generate(messages)
        return result["data"]

    async def run(self, session: Session, user_input: str) -> str:
        """
        Full agent loop for one user turn.

        1. Build context from memory
        2. Build system prompt
        3. Build message list
        4. Call LLM
        5. If LLM requests a tool: execute it, append result, call LLM again
        6. Save user message and final assistant response to memory
        7. Enforce memory policy
        8. Return the final response string
        """
        context = self.memory.build_context(session)
        system_prompt = self._build_system_prompt(user_input, context)
        messages = self._build_messages(session, system_prompt, user_input)

        user_context = {"user": self.user, "session": session}
        final_response = ""

        for iteration in range(MAX_TOOL_ITERATIONS):
            llm_output = await self._call_llm(messages)

            action = llm_output.get("action", "none")
            parameters = llm_output.get("parameters", {})
            response_text = llm_output.get("response", "")

            if action == "none":
                final_response = response_text
                break

            # LLM wants to use a tool
            tool = self.tool_registry.get_tool(action)
            if tool is None:
                # Unknown tool — treat as no-op and take the response text
                final_response = response_text or f"(Unknown tool requested: {action})"
                break

            tool_result = await tool.execute(parameters, user_context)

            # Append the assistant's tool request and the tool result to messages
            messages.append({
                "role": "assistant",
                "content": json.dumps(llm_output),
            })
            messages.append({
                "role": "tool",
                "content": f"Tool '{action}' returned: {tool_result}",
            })

            # Loop again — LLM will now compose the final answer using the tool result
        else:
            final_response = "I was unable to complete that request after several attempts."

        # Persist both sides of the conversation
        self.memory.save_message(session, "user", user_input)
        self.memory.save_message(session, "assistant", final_response)
        self.memory.touch_session(session)

        # Check and enforce storage quota
        self.memory.enforce_policy()

        return final_response

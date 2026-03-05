import json
from openai import AsyncOpenAI
from providers.base_provider import BaseProvider


class OpenAIProvider(BaseProvider):
    """
    OpenAI implementation of BaseProvider.

    Uses the user's own API key (BYOK).
    Expects the LLM to return valid JSON matching the agent response schema.
    """

    def __init__(self, api_key: str, model: str = "gpt-4o-mini"):
        if not api_key:
            raise ValueError("API key cannot be empty.")
        self.client = AsyncOpenAI(api_key=api_key)
        self.model = model

    def get_provider_name(self) -> str:
        return "openai"

    async def generate(self, messages: list[dict]) -> dict:
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.2,
        )

        content = response.choices[0].message.content

        try:
            parsed = json.loads(content)
        except json.JSONDecodeError:
            # If the model didn't return JSON, wrap it as a plain response
            parsed = {
                "thought": "",
                "action": "none",
                "parameters": {},
                "response": content,
            }

        return {
            "data": parsed,
            "usage": {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens,
            },
        }

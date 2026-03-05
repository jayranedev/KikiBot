import datetime
from tools.base_tool import BaseTool


class GetTimeTool(BaseTool):
    """Tier 1 core tool: returns the current date and time."""

    @property
    def name(self) -> str:
        return "get_time"

    @property
    def description(self) -> str:
        return "Returns the current date and time."

    @property
    def parameters_schema(self) -> dict:
        return {"type": "object", "properties": {}, "required": []}

    @property
    def tier(self) -> int:
        return 1

    async def execute(self, params: dict, user_context: dict) -> str:
        now = datetime.datetime.now()
        return now.strftime("%A, %d %B %Y — %I:%M %p")


class GetDateTool(BaseTool):
    """Tier 1 core tool: returns today's date."""

    @property
    def name(self) -> str:
        return "get_date"

    @property
    def description(self) -> str:
        return "Returns today's date."

    @property
    def parameters_schema(self) -> dict:
        return {"type": "object", "properties": {}, "required": []}

    @property
    def tier(self) -> int:
        return 1

    async def execute(self, params: dict, user_context: dict) -> str:
        return datetime.date.today().strftime("%A, %d %B %Y")

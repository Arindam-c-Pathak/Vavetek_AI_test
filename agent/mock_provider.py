
import json
from types import SimpleNamespace


class MockFunction:
    def __init__(self, name, arguments):
        self.name = name
        self.arguments = json.dumps(arguments)


class MockToolCall:
    def __init__(self, name, arguments):
        self.id = "mock_tool_call_1"
        self.type = "function"
        self.function = MockFunction(name, arguments)


class MockAssistantMessage:
    def __init__(self, content=None, tool_calls=None):
        self.content = content
        self.tool_calls = tool_calls or []

    def model_dump(self, exclude_none=True):
        result = {
            "role": "assistant",
            "content": self.content,
        }

        if self.tool_calls:
            result["tool_calls"] = [
                {
                    "id": call.id,
                    "type": call.type,
                    "function": {
                        "name": call.function.name,
                        "arguments": call.function.arguments,
                    },
                }
                for call in self.tool_calls
            ]

        return result


class MockCompletions:
    def create(self, model, messages, tools=None, tool_choice="auto"):
        """
        Simulate a simple tool-calling interaction.

        First call:
            Request route generation.

        Second call:
            Produce a response based on Python tool results.
        """

        user_message = next(
            (
                message.get("content", "")
                for message in messages
                if message.get("role") == "user"
            ),
            ""
        )

        tool_messages = [
            message for message in messages
            if message.get("role") == "tool"
        ]

        if not tool_messages:
            scene_id = self._extract_scene_id(user_message)

            arguments = {
                "scene_id": scene_id,
                "max_routes": 3,
                "max_attempts": 12,
            }

            message = MockAssistantMessage(
                tool_calls=[
                    MockToolCall(
                        name="generate_routes",
                        arguments=arguments
                    )
                ]
            )

        else:
            message = self._create_final_response(tool_messages)

        return SimpleNamespace(
            choices=[
                SimpleNamespace(message=message)
            ]
        )

    @staticmethod
    def _extract_scene_id(user_message):
        for line in user_message.splitlines():
            if line.lower().startswith("scene:"):
                return line.split(":", 1)[1].strip()

        raise ValueError("Scene identifier was not supplied.")

    @staticmethod
    def _create_final_response(tool_messages):
        try:
            tool_result = json.loads(tool_messages[-1]["content"])
        except (json.JSONDecodeError, TypeError):
            tool_result = {}

        if not tool_result.get("success"):
            content = (
                "The navigation tool could not generate routes. "
                "The result is based on the reported tool failure."
            )

        else:
            result = tool_result.get("result", {})
            routes = result.get("validated_routes", [])

            if routes:
                content = (
                    f"Python independently validated "
                    f"{len(routes)} candidate route(s). "
                    "The final result uses the computed route metrics."
                )
            else:
                content = (
                    "No valid candidate routes were returned "
                    "by the navigation tool."
                )

        return MockAssistantMessage(content=content)


class MockChat:
    def __init__(self):
        self.completions = MockCompletions()


class MockLLMClient:
    def __init__(self):
        self.chat = MockChat()

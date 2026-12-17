
import json
from types import SimpleNamespace

from agent.llm_agent import NavigationAgent
from agent.tool_executor import execute_tool


def test_execute_generate_routes_tool():
    arguments = json.dumps({
        "scene_id": "case_a",
        "max_routes": 3,
        "max_attempts": 12
    })

    result = execute_tool("generate_routes", arguments)

    assert result["success"] is True
    assert result["result"]["scene_id"] == "case_a"


def test_execute_validate_route_tool():
    arguments = json.dumps({
        "scene_id": "case_a",
        "waypoints": [
            [1, 5, 2],
            [1, 8, 2],
            [9, 8, 2],
            [9, 5, 2]
        ]
    })

    result = execute_tool("validate_route", arguments)

    assert result["success"] is True
    assert result["result"]["valid"] is True


def test_unknown_tool_is_rejected():
    result = execute_tool("unknown_tool", "{}")

    assert result["success"] is False


def test_malformed_tool_arguments_are_rejected():
    result = execute_tool("generate_routes", "not-json")

    assert result["success"] is False


class FakeMessage:

    def __init__(self, content=None, tool_calls=None):
        self.content = content
        self.tool_calls = tool_calls or {}

    def model_dump(self, exclude_none=True):
        return {
            "role": "assistant",
            "content": self.content,
            "tool_calls": self.tool_calls or None
        }


class FakeClient:

    def __init__(self):
        self.responses = [
            FakeMessage(
                tool_calls=[
                    SimpleNamespace(
                        id="call_1",
                        function=SimpleNamespace(
                            name="generate_routes",
                            arguments=json.dumps({
                                "scene_id": "case_a",
                                "max_routes": 3,
                                "max_attempts": 12
                            })
                        )
                    )
                ]
            ),
            FakeMessage(
                content="Routes generated and evaluated."
            )
        ]

        self.chat = SimpleNamespace(
            completions=SimpleNamespace(
                create=self.create
            )
        )

    def create(self, **kwargs):
        message = self.responses.pop(0)

        return SimpleNamespace(
            choices=[
                SimpleNamespace(message=message)
            ]
        )


def test_agent_calls_selected_tool():
    fake_client = FakeClient()

    agent = NavigationAgent(
        client=fake_client,
        model="test-model"
    )

    result = agent.run(
        user_request="Find three routes.",
        scene_id="case_a"
    )

    assert result["success"] is True
    assert result["attempt_count"] == 1
    assert len(result["tool_history"]) == 1
    assert result["tool_history"][0]["tool"] == "generate_routes"

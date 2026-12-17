
import json

from tools.schemas import (
    GenerateRoutesInput,
    ValidateRouteInput,
)

from tools.navigation_tools import (
    generate_routes_tool,
    validate_route_tool,
)


def execute_tool(
    tool_name: str,
    arguments: str
) -> dict:
    """
    Execute an LLM-selected navigation tool.

    Returns a JSON-compatible dictionary.
    """

    try:
        parsed_arguments = json.loads(arguments)

        if tool_name == "generate_routes":
            request = GenerateRoutesInput.model_validate(
                parsed_arguments
            )

            result = generate_routes_tool(request)

        elif tool_name == "validate_route":
            request = ValidateRouteInput.model_validate(
                parsed_arguments
            )

            result = validate_route_tool(request)

        else:
            return {
                "success": False,
                "error": f"Unknown tool: {tool_name}"
            }

        return {
            "success": True,
            "result": result.model_dump(mode="json")
        }

    except Exception as exc:
        return {
            "success": False,
            "error": str(exc)
        }


import json

from agent.provider import create_llm_client
from agent.tool_definitions import NAVIGATION_TOOLS
from agent.tool_executor import execute_tool
from agent.event_logger import EventLogger
from tools.schemas import ValidateRouteInput
from tools.navigation_tools import validate_route_tool


SYSTEM_PROMPT = """
You are an autonomous 3D navigation planning agent.

Interpret the user's request and use the available navigation tools.

Rules:
1. Use generate_routes to request candidate routes.
2. Never invent route coordinates or validation metrics.
3. Python independently validates every generated candidate.
4. Only routes confirmed valid by Python may be recommended.
5. Use the exact scene identifier supplied by the user.
6. Generate no more than three recommended routes.
7. Respect the requested ranking preference.
8. Explain recommendations using computed metrics.
9. Do not claim infeasibility without a proof.
10. Be concise and report limitations honestly.

You may call tools more than once when necessary.
"""


class NavigationAgent:
    def __init__(
        self,
        client=None,
        model=None,
        max_attempts=12,
        max_failed_calls=3,
        logger=None
    ):
        if client is None or model is None:
            configured_client, configured_model = create_llm_client()
            client = client or configured_client
            model = model or configured_model

        self.client = client
        self.model = model
        self.max_attempts = min(max(1, max_attempts), 12)
        self.max_failed_calls = min(max(0, max_failed_calls), 3)
        self.logger = logger or EventLogger()

    def _independently_validate(self, scene_id, tool_result):
        """
        Revalidate every candidate returned by the route generator.
        Return both accepted and rejected candidates for auditing.
        """
        if not tool_result.get("success"):
            return [], []

        generated = tool_result.get("result", {}).get("routes", [])
        validated_routes = []
        rejected_routes = []

        for route_index, route in enumerate(generated, start=1):
            route_id = route.get("route_id", f"candidate_{route_index}")

            try:
                validation_request = ValidateRouteInput(
                    scene_id=scene_id,
                    waypoints=route["waypoints"]
                )

                validation = validate_route_tool(validation_request)

                if not validation.valid:
                    rejected = {
                        "route_id": route_id,
                        "waypoints": route.get("waypoints"),
                        "errors": validation.errors
                    }
                    rejected_routes.append(rejected)

                    self.logger.log(
                        "route_validation",
                        scene_id=scene_id,
                        route_id=route_id,
                        valid=False,
                        errors=validation.errors
                    )
                    continue

                accepted = {
                    "route_id": route_id,
                    "waypoints": route["waypoints"],
                    "length_m": round(validation.length_m, 3),
                    "min_clearance_m": (
                        round(validation.min_clearance_m, 3)
                        if validation.min_clearance_m is not None
                        else None
                    ),
                    "valid": True
                }

                validated_routes.append(accepted)

                self.logger.log(
                    "route_validation",
                    scene_id=scene_id,
                    route_id=route_id,
                    valid=True,
                    length_m=accepted["length_m"],
                    min_clearance_m=accepted["min_clearance_m"]
                )

            except Exception as exc:
                rejected = {
                    "route_id": route_id,
                    "waypoints": route.get("waypoints"),
                    "errors": [f"{type(exc).__name__}: {exc}"]
                }
                rejected_routes.append(rejected)

                self.logger.log(
                    "route_validation",
                    scene_id=scene_id,
                    route_id=route_id,
                    valid=False,
                    errors=rejected["errors"]
                )

        return validated_routes, rejected_routes

    def run(self, user_request: str, scene_id: str) -> dict:
        self.logger.log(
            "agent_started",
            scene_id=scene_id,
            request=user_request,
            model=self.model
        )

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"Scene: {scene_id}\n"
                    f"Request: {user_request}"
                )
            }
        ]

        planning_attempts = 0
        failed_calls = 0
        tool_history = []
        validated_routes = []
        rejected_routes = []

        max_rounds = 36

        for round_number in range(1, max_rounds + 1):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    tools=NAVIGATION_TOOLS,
                    tool_choice="auto"
                )
            except Exception as exc:
                self.logger.log(
                    "llm_error",
                    scene_id=scene_id,
                    round=round_number,
                    error=f"{type(exc).__name__}: {exc}"
                )
                raise

            assistant_message = response.choices[0].message

            messages.append(
                assistant_message.model_dump(exclude_none=True)
            )

            if not assistant_message.tool_calls:
                result = {
                    "success": True,
                    "answer": assistant_message.content or "",
                    "attempt_count": planning_attempts,
                    "failed_tool_calls": failed_calls,
                    "validated_routes": validated_routes,
                    "rejected_routes": rejected_routes,
                    "tool_history": tool_history
                }

                self.logger.log(
                    "agent_completed",
                    scene_id=scene_id,
                    attempt_count=planning_attempts,
                    failed_tool_calls=failed_calls,
                    valid_route_count=len(validated_routes),
                    rejected_route_count=len(rejected_routes),
                    answer=result["answer"]
                )

                return result

            for tool_call in assistant_message.tool_calls:
                tool_name = tool_call.function.name
                arguments = tool_call.function.arguments

                if tool_name == "generate_routes":
                    if planning_attempts >= self.max_attempts:
                        result = {
                            "success": False,
                            "error": "Planning attempt limit reached."
                        }
                    else:
                        planning_attempts += 1

                        self.logger.log(
                            "tool_call",
                            scene_id=scene_id,
                            tool=tool_name,
                            attempt=planning_attempts,
                            arguments=arguments
                        )

                        result = execute_tool(tool_name, arguments)

                        if result["success"]:
                            independently_validated, independently_rejected = (
                                self._independently_validate(
                                    scene_id,
                                    result
                                )
                            )

                            for route in independently_validated:
                                if route not in validated_routes:
                                    validated_routes.append(route)

                            rejected_routes.extend(independently_rejected)

                            result = {
                                "success": True,
                                "result": {
                                    "validated_routes": independently_validated,
                                    "validated_count": len(
                                        independently_validated
                                    )
                                }
                            }

                else:
                    self.logger.log(
                        "tool_call",
                        scene_id=scene_id,
                        tool=tool_name,
                        attempt=planning_attempts,
                        arguments=arguments
                    )

                    result = execute_tool(tool_name, arguments)

                self.logger.log(
                    "tool_result",
                    scene_id=scene_id,
                    tool=tool_name,
                    attempt=planning_attempts,
                    success=result.get("success", False),
                    result=result
                )

                if not result["success"]:
                    failed_calls += 1

                    self.logger.log(
                        "tool_failure",
                        scene_id=scene_id,
                        tool=tool_name,
                        failed_call_count=failed_calls,
                        error=result.get("error")
                    )

                    if failed_calls <= self.max_failed_calls:
                        self.logger.log(
                            "retry",
                            scene_id=scene_id,
                            tool=tool_name,
                            retry_number=failed_calls,
                            remaining_retries=(
                                self.max_failed_calls - failed_calls
                            )
                        )

                tool_history.append({
                    "tool": tool_name,
                    "attempt": planning_attempts,
                    "result": result
                })

                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": json.dumps(result)
                })

                # Initial failed call plus up to three retries.
                if failed_calls > self.max_failed_calls:
                    error = "Tool failure retry limit exceeded."

                    self.logger.log(
                        "agent_failed",
                        scene_id=scene_id,
                        error=error,
                        failed_tool_calls=failed_calls
                    )

                    return {
                        "success": False,
                        "error": error,
                        "attempt_count": planning_attempts,
                        "failed_tool_calls": failed_calls,
                        "validated_routes": validated_routes,
                        "rejected_routes": rejected_routes,
                        "tool_history": tool_history
                    }

        error = "Agent interaction limit reached."

        self.logger.log(
            "agent_failed",
            scene_id=scene_id,
            error=error,
            attempt_count=planning_attempts
        )

        return {
            "success": False,
            "error": error,
            "attempt_count": planning_attempts,
            "failed_tool_calls": failed_calls,
            "validated_routes": validated_routes,
            "rejected_routes": rejected_routes,
            "tool_history": tool_history
        }

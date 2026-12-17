
from math import isfinite

from models.loader import load_scene
from navigation.planner import generate_routes
from navigation.validator import validate_route

from tools.schemas import (
    GenerateRoutesInput,
    GenerateRoutesOutput,
    RouteCandidate,
    ValidateRouteInput,
    ValidateRouteOutput,
)


def generate_routes_tool(
    request: GenerateRoutesInput
) -> GenerateRoutesOutput:
    """
    Generate and validate candidate routes for a scene.
    """

    scene_path = f"datasets/{request.scene_id}.json"
    scene = load_scene(scene_path)

    routes = generate_routes(
        scene,
        max_routes=request.max_routes,
        max_attempts=request.max_attempts
    )

    candidates = []

    for index, waypoints in enumerate(routes, start=1):
        validation = validate_route(scene, waypoints)

        # Never return an invalid route as a valid candidate.
        if not validation.valid:
            continue

        clearance = validation.min_clearance_m

        candidates.append(
            RouteCandidate(
                route_id=f"route_{index}",
                waypoints=waypoints,
                length_m=round(validation.length_m, 3),
                min_clearance_m=(
                    round(clearance, 3)
                    if isfinite(clearance)
                    else None
                )
            )
        )

    return GenerateRoutesOutput(
        scene_id=request.scene_id,
        routes=candidates,
        route_count=len(candidates)
    )


def validate_route_tool(
    request: ValidateRouteInput
) -> ValidateRouteOutput:
    """
    Independently validate a route against a scene.
    """

    scene_path = f"datasets/{request.scene_id}.json"
    scene = load_scene(scene_path)

    result = validate_route(
        scene,
        request.waypoints
    )

    clearance = result.min_clearance_m

    return ValidateRouteOutput(
        valid=result.valid,
        errors=result.errors,
        length_m=round(result.length_m, 3),
        min_clearance_m=(
            round(clearance, 3)
            if isfinite(clearance)
            else None
        )
    )

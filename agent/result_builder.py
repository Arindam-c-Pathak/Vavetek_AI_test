
from navigation.route_selection import rank_routes, routes_are_distinct
from navigation.feasibility import prove_infeasible
def _deduplicate_routes(routes):
    """
    Keep only routes that meet the project's distinctness requirement.
    """
    distinct = []

    for candidate in routes:
        candidate_waypoints = candidate["waypoints"]

        is_distinct = all(
            routes_are_distinct(
                candidate_waypoints,
                existing["waypoints"]
            )
            for existing in distinct
        )

        if is_distinct:
            distinct.append(candidate)

    return distinct


def _recommendation_reason(route, preference):
    """
    Generate a deterministic explanation for the recommended route.
    """
    length = route["length_m"]
    clearance = route["min_clearance_m"]

    if preference == "shortest":
        if clearance is None:
            return (
                f"Recommended for its shortest validated length "
                f"of {length:.3f} m."
            )

        return (
            f"Recommended for its shortest validated length "
            f"of {length:.3f} m, with a minimum clearance "
            f"of {clearance:.3f} m."
        )

    if clearance is None:
        return (
            f"Recommended under the clearance preference. "
            f"Route length: {length:.3f} m."
        )

    return (
        f"Recommended for its greatest validated minimum "
        f"clearance of {clearance:.3f} m, with a route "
        f"length of {length:.3f} m."
    )


def build_result(
    scene,
    scene_id,
    request,
    agent_result,
    infeasibility_proof=None
):
    """
    Build the final structured result using Python-controlled
    route data, ranking and status assignment.
    """
    if infeasibility_proof is None:
        infeasibility_proof = prove_infeasible(scene)

    attempt_count = min(
        max(0, agent_result.get("attempt_count", 0)),
        12
    )

    # Handle unrecovered agent or tool failures.
    if not agent_result.get("success", False):
        return {
            "scene_id": scene_id,
            "request": request,
            "status": "error",
            "attempt_count": attempt_count,
            "routes": [],
            "rejected_routes": [],
            "recommendation": None,
            "shortfall": {
                "kind": "error",
                "reason": "The request could not be completed."
            },
            "error": {
                "type": "AgentExecutionError",
                "message": agent_result.get(
                    "error",
                    "The navigation agent failed."
                )
            }
        }

    candidates = agent_result.get("validated_routes", [])

    # Only accept routes explicitly marked valid by Python validation.
    valid_routes = [
        route for route in candidates
        if route.get("valid") is True
    ]

    # Remove routes that do not meet the distinctness requirement.
    valid_routes = _deduplicate_routes(valid_routes)

    # Rank using the waypoint lists expected by route_selection.py.
    ranked_waypoints = rank_routes(
        [route["waypoints"] for route in valid_routes],
        scene
    )[:3]

    # Restore the original route metadata after ranking.
    ranked_routes = []

    for waypoints in ranked_waypoints:
        matching_route = next(
            route for route in valid_routes
            if route["waypoints"] == waypoints
        )

        ranked_routes.append(matching_route)

    # Determine the result status.
    if len(ranked_routes) == 3:
        status = "ok"
        shortfall = None

    elif len(ranked_routes) > 0:
        status = "partial"

        shortfall = {
            "kind": (
                "proven"
                if infeasibility_proof
                else "budget_exhausted"
            ),
            "reason": (
                infeasibility_proof
                if infeasibility_proof
                else "The planning budget ended before "
                     "three distinct valid routes were found."
            )
        }

    elif infeasibility_proof:
        status = "infeasible"

        shortfall = {
            "kind": "proven",
            "reason": infeasibility_proof
        }

    else:
        status = "not_found"

        shortfall = {
            "kind": "budget_exhausted",
            "reason": (
                "No valid route was found within the "
                "available planning budget. Infeasibility "
                "has not been proven."
            )
        }

    # Select the highest-ranked route.
    recommendation = None

    if ranked_routes:
        best_route = ranked_routes[0]

        recommendation = {
            "route_id": best_route["route_id"],
            "reason": _recommendation_reason(
                best_route,
                scene.preference
            )
        }
    # Remove internal validation fields before producing the final output.
    final_routes = [
        {
            "route_id": route["route_id"],
            "waypoints": route["waypoints"],
            "length_m": route["length_m"],
            "min_clearance_m": route["min_clearance_m"]
        }
        for route in ranked_routes
    ]

    return {
        "scene_id": scene_id,
        "request": request,
        "status": status,
        "attempt_count": attempt_count,
        "routes": final_routes,
        "rejected_routes": [],
        "recommendation": recommendation,
        "shortfall": shortfall,
        "error": None
    }

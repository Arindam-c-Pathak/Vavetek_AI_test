
from dataclasses import dataclass, field
from math import isclose, isfinite

from models.scene import Scene, Vector3
from navigation.geometry import (
    route_length,
    route_min_clearance
)


@dataclass
class ValidationResult:
    valid: bool
    errors: list[str] = field(default_factory=list)
    length_m: float = 0.0
    min_clearance_m: float = 0.0


def validate_route(
    scene: Scene,
    waypoints: list[Vector3]
) -> ValidationResult:
    """
    Validate a complete route against all scene constraints.

    Checks:
    - Waypoint count
    - Start and goal coordinates
    - Operating boundaries
    - Maximum altitude
    - Obstacle clearance along every segment
    - Maximum travel distance
    """

    errors = []

    # 1. Check waypoint count
    if len(waypoints) < 2:
        errors.append("Route must contain at least two waypoints.")

    if len(waypoints) > 30:
        errors.append("Route cannot contain more than 30 waypoints.")

    # 2. Check coordinate structure and finite values
    for index, point in enumerate(waypoints):

        if len(point) != 3:
            errors.append(
                f"Waypoint {index} must have exactly 3 coordinates."
            )
            continue

        if not all(isfinite(value) for value in point):
            errors.append(
                f"Waypoint {index} contains a non-finite coordinate."
            )

    # Stop further geometric calculations if coordinates are malformed.
    if errors:
        return ValidationResult(
            valid=False,
            errors=errors
        )

    # 3. Check route endpoints
    if not all(
        isclose(a, b, rel_tol=0.0, abs_tol=1e-9)
        for a, b in zip(waypoints[0], scene.start)
    ):
        errors.append("First waypoint must equal the scene start.")

    if not all(
        isclose(a, b, rel_tol=0.0, abs_tol=1e-9)
        for a, b in zip(waypoints[-1], scene.goal)
    ):
        errors.append("Last waypoint must equal the scene goal.")

    # 4. Check operating boundaries and altitude
    for index, point in enumerate(waypoints):

        for axis in range(3):

            if (
                point[axis] < scene.bounds.min[axis]
                or point[axis] > scene.bounds.max[axis]
            ):
                errors.append(
                    f"Waypoint {index} is outside operating bounds."
                )
                break

        if point[2] > scene.max_altitude:
            errors.append(
                f"Waypoint {index} exceeds maximum altitude."
            )

    # 5. Calculate route length
    length = route_length(waypoints)

    if length > scene.max_distance:
        errors.append(
            f"Route length {length:.3f} m exceeds maximum "
            f"distance {scene.max_distance:.3f} m."
        )

    # 6. Calculate minimum clearance across every segment
    min_clearance = route_min_clearance(
        waypoints,
        scene.obstacles
    )

    # The assignment allows a tolerance of 1e-6 metres.
    if min_clearance + 1e-6 < scene.clearance:
        errors.append(
            f"Route clearance {min_clearance:.6f} m is below "
            f"required clearance {scene.clearance:.6f} m."
        )

    # 7. Return structured validation result
    return ValidationResult(
        valid=len(errors) == 0,
        errors=errors,
        length_m=length,
        min_clearance_m=min_clearance
    )

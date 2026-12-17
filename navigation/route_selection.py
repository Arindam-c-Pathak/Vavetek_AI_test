
from functools import cmp_to_key
from math import ceil

from models.scene import Scene, Vector3
from navigation.geometry import (
    distance_3d,
    route_length,
    route_min_clearance,
)


DISTINCT_DISTANCE = 1.5
SAMPLE_INTERVAL = 0.02
TIE_TOLERANCE = 0.001


def sample_route(
    waypoints: list[Vector3],
    interval: float = SAMPLE_INTERVAL
) -> list[Vector3]:
    """
    Sample points along every route segment.

    The maximum distance between consecutive samples is
    approximately equal to the specified interval.
    """

    if not waypoints:
        return []

    samples = [waypoints[0]]

    for start, end in zip(waypoints, waypoints[1:]):
        length = distance_3d(start, end)
        divisions = max(1, ceil(length / interval))

        for step in range(1, divisions + 1):
            ratio = step / divisions

            point = tuple(
                start[axis] + (end[axis] - start[axis]) * ratio
                for axis in range(3)
            )

            samples.append(point)

    return samples


def directed_route_separation(
    route_a: list[Vector3],
    route_b: list[Vector3]
) -> float:
    """
    Measures the greatest distance from a sampled point
    on route A to its nearest sampled point on route B.
    """

    samples_a = sample_route(route_a)
    samples_b = sample_route(route_b)

    if not samples_a or not samples_b:
        return 0.0

    greatest_separation = 0.0

    for point_a in samples_a:
        nearest_distance = min(
            distance_3d(point_a, point_b)
            for point_b in samples_b
        )

        greatest_separation = max(
            greatest_separation,
            nearest_distance
        )

    return greatest_separation


def routes_are_distinct(
    route_a: list[Vector3],
    route_b: list[Vector3]
) -> bool:
    """
    Two routes are distinct if at least one route contains
    a sampled point at least 1.5 m from every sampled point
    on the other route.

    The comparison is performed in both directions.
    """

    separation_ab = directed_route_separation(
        route_a,
        route_b
    )

    separation_ba = directed_route_separation(
        route_b,
        route_a
    )

    return (
        separation_ab >= DISTINCT_DISTANCE
        or separation_ba >= DISTINCT_DISTANCE
    )


def compare_routes(
    route_a: list[Vector3],
    route_b: list[Vector3],
    scene: Scene
) -> int:
    """
    Compare two routes using the scene's ranking preference.

    Returns:
        -1 if route A ranks higher
         1 if route B ranks higher
         0 if they are equivalent under the ranking rules
    """

    length_a = route_length(route_a)
    length_b = route_length(route_b)

    clearance_a = route_min_clearance(
        route_a,
        scene.obstacles
    )

    clearance_b = route_min_clearance(
        route_b,
        scene.obstacles
    )

    if scene.preference == "shortest":
        primary_a, primary_b = length_a, length_b
        secondary_a, secondary_b = clearance_a, clearance_b
        primary_descending = False
        secondary_descending = True

    else:
        primary_a, primary_b = clearance_a, clearance_b
        secondary_a, secondary_b = length_a, length_b
        primary_descending = True
        secondary_descending = False

    # Compare the primary metric.
    if abs(primary_a - primary_b) > TIE_TOLERANCE:
        if primary_descending:
            return -1 if primary_a > primary_b else 1

        return -1 if primary_a < primary_b else 1

    # Primary metrics are tied: compare the secondary metric.
    if secondary_a != secondary_b:
        if secondary_descending:
            return -1 if secondary_a > secondary_b else 1

        return -1 if secondary_a < secondary_b else 1

    # Fewer waypoints wins the next tie-break.
    if len(route_a) != len(route_b):
        return -1 if len(route_a) < len(route_b) else 1

    # Final tie-break: lexicographical waypoint order.
    if route_a < route_b:
        return -1

    if route_a > route_b:
        return 1

    return 0


def rank_routes(
    routes: list[list[Vector3]],
    scene: Scene
) -> list[list[Vector3]]:
    """Return routes in their required ranking order."""

    return sorted(
        routes,
        key=cmp_to_key(
            lambda a, b: compare_routes(a, b, scene)
        )
    )

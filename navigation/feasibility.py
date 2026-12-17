
from math import dist

from navigation.geometry import point_box_distance


TOLERANCE = 1e-6


def _allowed_ranges(scene):
    """
    Return the permitted coordinate ranges for X, Y and Z.
    The altitude cap may further restrict the Z range.
    """
    lower = scene.bounds.min
    upper = (
        scene.bounds.max[0],
        scene.bounds.max[1],
        min(scene.bounds.max[2], scene.max_altitude)
    )

    return lower, upper


def _point_is_in_allowed_space(scene, point):
    lower, upper = _allowed_ranges(scene)

    return all(
        lower[i] - TOLERANCE <= point[i] <= upper[i] + TOLERANCE
        for i in range(3)
    )


def prove_infeasible(scene):
    """
    Return a deterministic proof explanation when a simple geometric
    impossibility can be established.

    Return None when this function cannot prove infeasibility.
    It does not attempt to prove every possible infeasible scene.
    """

    # A start or goal outside the permitted operating space is impossible.
    if not _point_is_in_allowed_space(scene, scene.start):
        return "The start point lies outside the permitted operating space."

    if not _point_is_in_allowed_space(scene, scene.goal):
        return "The goal point lies outside the permitted operating space."

    # The drone cannot begin or finish inside an obstacle's clearance zone.
    for obstacle in scene.obstacles:
        start_distance = point_box_distance(scene.start, obstacle)
        goal_distance = point_box_distance(scene.goal, obstacle)

        if start_distance < scene.clearance - TOLERANCE:
            return (
                f"The start point violates the required clearance "
                f"from obstacle {obstacle.id}."
            )

        if goal_distance < scene.clearance - TOLERANCE:
            return (
                f"The goal point violates the required clearance "
                f"from obstacle {obstacle.id}."
            )

    # Even a straight-line route cannot be shorter than this distance.
    if dist(scene.start, scene.goal) > scene.max_distance + TOLERANCE:
        return (
            "The direct start-to-goal distance exceeds the maximum "
            "permitted travel distance."
        )

    lower, upper = _allowed_ranges(scene)

    # Check whether an obstacle forms a complete wall across one
    # coordinate direction of the permitted operating space.
    for obstacle in scene.obstacles:
        obstacle_min = obstacle.min
        obstacle_max = obstacle.max

        for axis in range(3):
            other_axes = [
                index for index in range(3)
                if index != axis
            ]

            # The obstacle must cover the complete permitted
            # cross-section in both other dimensions.
            covers_cross_section = all(
                obstacle_min[index] <= lower[index] + TOLERANCE
                and obstacle_max[index] >= upper[index] - TOLERANCE
                for index in other_axes
            )

            if not covers_cross_section:
                continue

            start_axis = scene.start[axis]
            goal_axis = scene.goal[axis]

            wall_min = obstacle_min[axis]
            wall_max = obstacle_max[axis]

            separates_points = (
                start_axis < wall_min - TOLERANCE
                and goal_axis > wall_max + TOLERANCE
            ) or (
                goal_axis < wall_min - TOLERANCE
                and start_axis > wall_max + TOLERANCE
            )

            if separates_points:
                axis_name = "XYZ"[axis]

                return (
                    f"Obstacle {obstacle.id} forms a complete barrier "
                    f"across the permitted cross-section along the "
                    f"{axis_name}-axis. The start and goal lie on "
                    f"opposite sides, so every continuous route must "
                    f"intersect the obstacle."
                )
            if scene.clearance <= TOLERANCE:
                continue

    # No proof found. This does NOT mean the scene is feasible.
    return None

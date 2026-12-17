
import math

from models.scene import Vector3, Obstacle


def distance_3d(a: Vector3, b: Vector3) -> float:
    """
    Calculate Euclidean distance between two 3D points.
    """

    return math.sqrt(
        (b[0] - a[0]) ** 2
        + (b[1] - a[1]) ** 2
        + (b[2] - a[2]) ** 2
    )


def segment_length(start: Vector3, end: Vector3) -> float:
    """
    Calculate the length of a straight segment.
    """

    return distance_3d(start, end)


def point_box_distance(
    point: Vector3,
    obstacle: Obstacle
) -> float:
    """
    Calculate the shortest Euclidean distance
    between a point and an axis-aligned box.
    """

    squared_distance = 0.0

    for axis in range(3):

        if point[axis] < obstacle.min[axis]:
            difference = obstacle.min[axis] - point[axis]

        elif point[axis] > obstacle.max[axis]:
            difference = point[axis] - obstacle.max[axis]

        else:
            difference = 0.0

        squared_distance += difference ** 2

    return math.sqrt(squared_distance)


def segment_box_distance(
    start: Vector3,
    end: Vector3,
    obstacle: Obstacle
) -> float:
    """
    Calculate the minimum Euclidean distance between
    a complete line segment and an axis-aligned box.

    Uses piecewise quadratic minimization.
    """

    direction = tuple(
        end[i] - start[i] for i in range(3)
    )

    # Find parameter values where the segment
    # crosses the six planes of the box.
    breakpoints = [0.0, 1.0]

    for axis in range(3):

        if abs(direction[axis]) < 1e-12:
            continue

        for boundary in (
            obstacle.min[axis],
            obstacle.max[axis]
        ):

            t = (
                boundary - start[axis]
            ) / direction[axis]

            if 0.0 < t < 1.0:
                breakpoints.append(t)

    breakpoints = sorted(set(breakpoints))

    def squared_distance(t: float) -> float:

        total = 0.0

        for axis in range(3):

            coordinate = (
                start[axis] + t * direction[axis]
            )

            if coordinate < obstacle.min[axis]:
                difference = (
                    obstacle.min[axis] - coordinate
                )

            elif coordinate > obstacle.max[axis]:
                difference = (
                    coordinate - obstacle.max[axis]
                )

            else:
                difference = 0.0

            total += difference ** 2

        return total

    candidates = list(breakpoints)

    # Within each interval, the active box faces
    # are fixed, making squared distance quadratic.
    for left, right in zip(
        breakpoints[:-1],
        breakpoints[1:]
    ):

        midpoint = (left + right) / 2.0

        numerator = 0.0
        denominator = 0.0

        for axis in range(3):

            coordinate = (
                start[axis] + midpoint * direction[axis]
            )

            if coordinate < obstacle.min[axis]:
                offset = start[axis] - obstacle.min[axis]

            elif coordinate > obstacle.max[axis]:
                offset = start[axis] - obstacle.max[axis]

            else:
                continue

            numerator += direction[axis] * offset
            denominator += direction[axis] ** 2

        if denominator > 0:

            optimum = -numerator / denominator

            optimum = max(
                left,
                min(right, optimum)
            )

            candidates.append(optimum)

    minimum_squared = min(
        squared_distance(t) for t in candidates
    )

    return math.sqrt(max(0.0, minimum_squared))


def route_length(waypoints: list[Vector3]) -> float:
    """
    Calculate the total length of a route.
    """

    return sum(
        segment_length(waypoints[i], waypoints[i + 1])
        for i in range(len(waypoints) - 1)
    )


def route_min_clearance(
    waypoints: list[Vector3],
    obstacles: list[Obstacle]
) -> float:
    """
    Calculate minimum clearance across every
    segment and every obstacle.
    """

    if not obstacles:
        return math.inf

    if len(waypoints) == 1:
        return min(
            point_box_distance(waypoints[0], obstacle)
            for obstacle in obstacles
        )

    minimum = math.inf

    for i in range(len(waypoints) - 1):

        for obstacle in obstacles:

            clearance = segment_box_distance(
                waypoints[i],
                waypoints[i + 1],
                obstacle
            )

            minimum = min(minimum, clearance)

    return minimum

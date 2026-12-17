
import heapq
import itertools
from navigation.validator import validate_route
from navigation.route_selection import (
    routes_are_distinct,
    rank_routes,
)
from models.scene import Scene, Vector3
from navigation.geometry import (
    distance_3d,
    point_box_distance,
    segment_box_distance
)


def point_is_usable(scene: Scene, point: Vector3) -> bool:
    """
    Check whether a navigation point satisfies
    the operating boundaries, altitude and clearance.
    """

    for axis in range(3):
        if not (
            scene.bounds.min[axis] <= point[axis]
            <= scene.bounds.max[axis]
        ):
            return False

    if point[2] > scene.max_altitude:
        return False

    for obstacle in scene.obstacles:
        if point_box_distance(point, obstacle) + 1e-6 < scene.clearance:
            return False

    return True


def segment_is_usable(
    scene: Scene,
    start: Vector3,
    end: Vector3
) -> bool:
    """
    Check whether an entire segment satisfies
    the operating constraints.
    """

    if not point_is_usable(scene, start):
        return False

    if not point_is_usable(scene, end):
        return False

    for obstacle in scene.obstacles:
        clearance = segment_box_distance(
            start, end, obstacle
        )

        if clearance + 1e-6 < scene.clearance:
            return False

    return True



def generate_candidate_points(
    scene: Scene,
    margin: float = 0.05
) -> list[Vector3]:
    """
    Generate candidate waypoints around obstacles using
    multiple clearance offsets.

    Smaller offsets produce shorter routes close to obstacles.
    Larger offsets allow the planner to explore routes with
    greater obstacle clearance.
    """

    points = {scene.start, scene.goal}

    # Explore several distances beyond the required clearance.
    extra_margins = [
        margin,
        0.5,
        1.0,
        1.5,
        2.0,
        3.0
    ]

    offsets = sorted({
        round(scene.clearance + extra, 6)
        for extra in extra_margins
    })

    for obstacle in scene.obstacles:

        # Include obstacle midpoints as possible navigation levels.
        midpoints = [
            (obstacle.min[axis] + obstacle.max[axis]) / 2
            for axis in range(3)
        ]

        for offset in offsets:

            coordinates = []

            for axis in range(3):
                coordinates.append([
                    obstacle.min[axis] - offset,
                    midpoints[axis],
                    obstacle.max[axis] + offset
                ])

            for x, y, z in itertools.product(*coordinates):

                point = tuple(
                    round(value, 6)
                    for value in (x, y, z)
                )

                if point_is_usable(scene, point):
                    points.add(point)

    return sorted(points)

def build_visibility_graph(
    scene: Scene,
    points: list[Vector3]
) -> dict[Vector3, list[tuple[Vector3, float]]]:
    """
    Connect every pair of points that can be
    joined by a valid straight segment.
    """

    graph = {point: [] for point in points}

    for i in range(len(points)):

        for j in range(i + 1, len(points)):

            start = points[i]
            end = points[j]

            if segment_is_usable(scene, start, end):

                weight = distance_3d(start, end)

                graph[start].append((end, weight))
                graph[end].append((start, weight))

    return graph


def find_shortest_path(
    graph: dict,
    start: Vector3,
    goal: Vector3,
    blocked_edges: set | None = None
) -> list[Vector3] | None:
    """
    Find the shortest path using Dijkstra's algorithm.

    Previously used edges can be excluded to
    encourage alternative routes.
    """

    if blocked_edges is None:
        blocked_edges = set()

    distances = {point: float("inf") for point in graph}
    previous = {}

    distances[start] = 0.0

    queue = [(0.0, start)]

    while queue:

        current_distance, current = heapq.heappop(queue)

        if current_distance > distances[current] + 1e-12:
            continue

        if current == goal:
            break

        for neighbor, weight in graph[current]:

            edge = frozenset((current, neighbor))

            if edge in blocked_edges:
                continue

            new_distance = current_distance + weight

            if new_distance < distances[neighbor]:

                distances[neighbor] = new_distance
                previous[neighbor] = current

                heapq.heappush(
                    queue,
                    (new_distance, neighbor)
                )

    if distances[goal] == float("inf"):
        return None

    path = []
    current = goal

    while current != start:
        path.append(current)
        current = previous[current]

    path.append(start)

    return list(reversed(path))


def generate_routes(
    scene: Scene,
    max_routes: int = 3,
    max_attempts: int = 12
) -> list[list[Vector3]]:
    """
    Generate up to three valid, distinct routes.

    Candidate routes are generated through the visibility graph.
    Every candidate is independently validated before acceptance.
    """

    points = generate_candidate_points(scene)
    graph = build_visibility_graph(scene, points)

    valid_routes = []

    # Each entry contains the edges that must be blocked
    # during the next path search.
    pending_blocks = [frozenset()]
    visited_blocks = set()

    attempts = 0

    while pending_blocks and attempts < max_attempts:
        blocked_edges = pending_blocks.pop(0)

        if blocked_edges in visited_blocks:
            continue

        visited_blocks.add(blocked_edges)

        # Generate a candidate using the current blocked edges.
        candidate = find_shortest_path(
            graph,
            scene.start,
            scene.goal,
            blocked_edges=blocked_edges
        )

        attempts += 1

        if candidate is None:
            continue

        # Validate the complete candidate route.
        validation = validate_route(scene, candidate)

        if validation.valid:
            # Reject routes that are not sufficiently distinct.
            distinct = all(
                routes_are_distinct(candidate, existing)
                for existing in valid_routes
            )

            if distinct:
                valid_routes.append(candidate)

        # Explore alternatives by blocking individual edges
        # from this candidate.
        for start, end in zip(candidate, candidate[1:]):
            edge = frozenset((start, end))
            new_blocks = blocked_edges | {edge}

            if new_blocks not in visited_blocks:
                pending_blocks.append(new_blocks)

        if len(valid_routes) >= max_routes:
            break

    # Apply the requested preference and tie-breaking rules.
    return rank_routes(valid_routes, scene)

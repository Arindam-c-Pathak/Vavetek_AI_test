
from models.loader import load_scene
from navigation.route_selection import routes_are_distinct, rank_routes
from navigation.planner import (
    generate_candidate_points,
    build_visibility_graph,
    find_shortest_path,
    generate_routes
)

from navigation.validator import validate_route


def test_candidate_generation():
    scene = load_scene("datasets/case_a.json")

    points = generate_candidate_points(scene)

    assert scene.start in points
    assert scene.goal in points
    assert len(points) > 2


def test_graph_generation():
    scene = load_scene("datasets/case_a.json")

    points = generate_candidate_points(scene)
    graph = build_visibility_graph(scene, points)

    assert scene.start in graph
    assert scene.goal in graph


def test_shortest_path_generation():
    scene = load_scene("datasets/case_a.json")

    points = generate_candidate_points(scene)
    graph = build_visibility_graph(scene, points)

    route = find_shortest_path(
        graph,
        scene.start,
        scene.goal
    )

    assert route is not None
    assert route[0] == scene.start
    assert route[-1] == scene.goal


def test_generated_routes_are_valid():
    scene = load_scene("datasets/case_a.json")

    routes = generate_routes(scene)

    assert len(routes) >= 1

    for route in routes:
        result = validate_route(scene, route)
        assert result.valid is True


def test_case_b_generates_route():
    scene = load_scene("datasets/case_b.json")

    routes = generate_routes(scene)

    assert len(routes) >= 1

    for route in routes:
        assert validate_route(scene, route).valid


def test_case_c_has_no_candidate_route():
    scene = load_scene("datasets/case_c.json")

    routes = generate_routes(scene)

    assert routes == []


def test_generated_routes_are_distinct():
    scene = load_scene("datasets/case_a.json")
    routes = generate_routes(scene)

    for index, route_a in enumerate(routes):
        for route_b in routes[index + 1:]:
            assert routes_are_distinct(route_a, route_b)


def test_generated_routes_follow_scene_preference():
    scene = load_scene("datasets/case_a.json")
    routes = generate_routes(scene)

    ranked = rank_routes(routes, scene)

    assert routes == ranked


def test_planner_respects_max_routes():
    scene = load_scene("datasets/case_a.json")

    routes = generate_routes(scene, max_routes=2)

    assert len(routes) <= 2


def test_planner_respects_attempt_limit():
    scene = load_scene("datasets/case_a.json")

    routes = generate_routes(
        scene,
        max_routes=3,
        max_attempts=1
    )

    assert len(routes) <= 1
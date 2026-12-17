
from models.loader import load_scene
from navigation.route_selection import (
    routes_are_distinct,
    sample_route,
    rank_routes,
)


def test_route_sampling():
    route = [
        (0, 0, 0),
        (1, 0, 0)
    ]

    samples = sample_route(route)

    assert samples[0] == (0, 0, 0)
    assert samples[-1] == (1, 0, 0)
    assert len(samples) > 2


def test_identical_routes_are_not_distinct():
    route = [
        (1, 5, 2),
        (1, 8, 2),
        (9, 8, 2),
        (9, 5, 2)
    ]

    assert routes_are_distinct(route, route) is False


def test_parallel_routes_are_distinct():
    route_a = [
        (1, 5, 2),
        (9, 5, 2)
    ]

    route_b = [
        (1, 8, 2),
        (9, 8, 2)
    ]

    assert routes_are_distinct(route_a, route_b) is True


def test_small_route_difference_is_not_distinct():
    route_a = [
        (1, 5, 2),
        (9, 5, 2)
    ]

    route_b = [
        (1, 5.5, 2),
        (9, 5.5, 2)
    ]

    assert routes_are_distinct(route_a, route_b) is False


def test_shortest_preference_ranking():
    scene = load_scene("datasets/case_a.json")

    short_route = [
        (1, 5, 2),
        (1, 8, 2),
        (9, 8, 2),
        (9, 5, 2)
    ]

    long_route = [
        (1, 5, 2),
        (1, 9, 2),
        (9, 9, 2),
        (9, 5, 2)
    ]

    ranked = rank_routes(
        [long_route, short_route],
        scene
    )

    assert ranked[0] == short_route


def test_clearance_preference_ranking():
    scene = load_scene("datasets/case_a.json")
    scene.preference = "clearance"

    lower_route = [
        (1, 5, 2),
        (1, 8, 2),
        (9, 8, 2),
        (9, 5, 2)
    ]

    higher_route = [
        (1, 5, 2),
        (1, 9, 2),
        (9, 9, 2),
        (9, 5, 2)
    ]

    ranked = rank_routes(
        [lower_route, higher_route],
        scene
    )

    assert ranked[0] == higher_route

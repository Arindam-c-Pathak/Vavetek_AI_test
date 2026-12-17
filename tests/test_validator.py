
import pytest

from models.loader import load_scene
from navigation.validator import validate_route


case_a = load_scene("datasets/case_a.json")


def test_valid_route():
    route = [
        (1, 5, 2),
        (1, 8, 2),
        (9, 8, 2),
        (9, 5, 2)
    ]

    result = validate_route(case_a, route)

    assert result.valid is True
    assert result.errors == []
    assert result.length_m == pytest.approx(14.0)
    assert result.min_clearance_m == pytest.approx(1.0)


def test_direct_collision():
    route = [
        (1, 5, 2),
        (9, 5, 2)
    ]

    result = validate_route(case_a, route)

    assert result.valid is False
    assert any("clearance" in error for error in result.errors)


def test_insufficient_clearance():
    route = [
        (1, 5, 2),
        (1, 7.5, 2),
        (9, 7.5, 2),
        (9, 5, 2)
    ]

    result = validate_route(case_a, route)

    assert result.valid is True
    assert result.min_clearance_m == pytest.approx(0.5)


def test_wrong_start():
    route = [
        (2, 5, 2),
        (1, 8, 2),
        (9, 8, 2),
        (9, 5, 2)
    ]

    result = validate_route(case_a, route)

    assert result.valid is False
    assert any("start" in error for error in result.errors)


def test_exceeds_altitude():
    route = [
        (1, 5, 2),
        (1, 8, 10),
        (9, 8, 10),
        (9, 5, 2)
    ]

    result = validate_route(case_a, route)

    assert result.valid is False
    assert any("altitude" in error for error in result.errors)


def test_exceeds_bounds():
    route = [
        (1, 5, 2),
        (11, 8, 2),
        (9, 5, 2)
    ]

    result = validate_route(case_a, route)

    assert result.valid is False
    assert any("bounds" in error for error in result.errors)


def test_exceeds_max_distance():
    route = [
        (1, 5, 2),
        (1, 0, 2),
        (9, 0, 2),
        (9, 10, 2),
        (1, 10, 2),
        (1, 5, 2),
        (9, 5, 2)
    ]

    result = validate_route(case_a, route)

    assert result.valid is False
    assert any(
        "distance" in error
        for error in result.errors
    )
def test_too_many_waypoints():
    route = (
        [(1, 5, 2)]
        + [(2, 5, 2)] * 29
        + [(9, 5, 2)]
    )

    result = validate_route(case_a, route)

    assert result.valid is False
    assert any(
        "30 waypoints" in error
        for error in result.errors
    )

def test_case_b_valid_route():
    case_b = load_scene("datasets/case_b.json")

    route = [
        (1, 5, 2),
        (1, 8, 2),
        (9, 8, 2),
        (9, 5, 2)
    ]

    result = validate_route(case_b, route)

    assert result.valid is True


def test_case_c_direct_route_invalid():
    case_c = load_scene("datasets/case_c.json")

    route = [
        (1, 5, 2),
        (9, 5, 2)
    ]

    result = validate_route(case_c, route)

    assert result.valid is False


import pytest

from tools.schemas import (
    GenerateRoutesInput,
    ValidateRouteInput,
)

from tools.navigation_tools import (
    generate_routes_tool,
    validate_route_tool,
)


def test_generate_routes_tool_case_a():
    request = GenerateRoutesInput(
        scene_id="case_a",
        max_routes=3
    )

    result = generate_routes_tool(request)

    assert result.scene_id == "case_a"
    assert result.route_count == len(result.routes)

    for route in result.routes:
        assert route.length_m > 0
        assert len(route.waypoints) >= 2


def test_generate_routes_tool_case_b():
    request = GenerateRoutesInput(
        scene_id="case_b"
    )

    result = generate_routes_tool(request)

    assert result.scene_id == "case_b"
    assert result.route_count >= 1


def test_generate_routes_tool_case_c():
    request = GenerateRoutesInput(
        scene_id="case_c"
    )

    result = generate_routes_tool(request)

    assert result.route_count == 0
    assert result.routes == []


def test_validate_route_tool_valid_route():
    request = ValidateRouteInput(
        scene_id="case_a",
        waypoints=[
            (1, 5, 2),
            (1, 8, 2),
            (9, 8, 2),
            (9, 5, 2)
        ]
    )

    result = validate_route_tool(request)

    assert result.valid is True
    assert result.errors == []
    assert result.length_m > 0


def test_validate_route_tool_invalid_route():
    request = ValidateRouteInput(
        scene_id="case_a",
        waypoints=[
            (1, 5, 2),
            (9, 5, 2)
        ]
    )

    result = validate_route_tool(request)

    assert result.valid is False
    assert len(result.errors) > 0


def test_generate_routes_rejects_invalid_limits():
    with pytest.raises(ValueError):
        GenerateRoutesInput(
            scene_id="case_a",
            max_routes=4
        )

    with pytest.raises(ValueError):
        GenerateRoutesInput(
            scene_id="case_a",
            max_attempts=13
        )


def test_tool_rejects_unknown_scene():
    request = GenerateRoutesInput(
        scene_id="unknown_scene"
    )

    with pytest.raises(FileNotFoundError):
        generate_routes_tool(request)

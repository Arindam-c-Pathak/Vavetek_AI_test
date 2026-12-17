
import json
import pytest

from agent.result_writer import validate_result, write_result


@pytest.fixture
def valid_result():
    return {
        "scene_id": "case_a",
        "request": "Find three routes.",
        "status": "ok",
        "attempt_count": 3,
        "routes": [
            {
                "route_id": "R1",
                "waypoints": [[1, 5, 2], [3, 2, 2], [7, 2, 2], [9, 5, 2]],
                "length_m": 11.211,
                "min_clearance_m": 1.0
            },
            {
                "route_id": "R2",
                "waypoints": [[1, 5, 2], [3, 8, 2], [7, 8, 2], [9, 5, 2]],
                "length_m": 11.211,
                "min_clearance_m": 1.0
            },
            {
                "route_id": "R3",
                "waypoints": [[1, 5, 2], [2, 1, 2], [8, 1, 2], [9, 5, 2]],
                "length_m": 13.0,
                "min_clearance_m": 1.0
            }
        ],
        "rejected_routes": [],
        "recommendation": {
            "route_id": "R1",
            "reason": "Shortest validated route."
        },
        "shortfall": None,
        "error": None
    }


def test_valid_result_passes_schema(valid_result):
    assert validate_result(valid_result) is True


def test_invalid_status_fails_schema(valid_result):
    valid_result["status"] = "unknown"

    with pytest.raises(ValueError):
        validate_result(valid_result)


def test_missing_required_field_fails_schema(valid_result):
    del valid_result["scene_id"]

    with pytest.raises(ValueError):
        validate_result(valid_result)


def test_writer_creates_json_file(valid_result, tmp_path):
    output = tmp_path / "result.json"

    written_path = write_result(valid_result, output)

    assert written_path.exists()

    with output.open("r", encoding="utf-8") as file:
        saved_result = json.load(file)

    assert saved_result == valid_result


def test_writer_does_not_write_invalid_result(valid_result, tmp_path):
    output = tmp_path / "invalid.json"
    valid_result["attempt_count"] = 50

    with pytest.raises(ValueError):
        write_result(valid_result, output)

    assert not output.exists()


def test_error_result_passes_schema(valid_result):
    error_result = {
        "scene_id": "case_a",
        "request": "Find a route.",
        "status": "error",
        "attempt_count": 1,
        "routes": [],
        "rejected_routes": [],
        "recommendation": None,
        "shortfall": {
            "kind": "error",
            "reason": "The request could not be completed."
        },
        "error": {
            "type": "AgentExecutionError",
            "message": "Simulated failure."
        }
    }

    assert validate_result(error_result) is True

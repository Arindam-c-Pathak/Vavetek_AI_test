
import pytest

from models.loader import load_scene
from agent.result_builder import build_result


@pytest.fixture
def scene():
    return load_scene("datasets/case_a.json")


@pytest.fixture
def agent_result():
    return {
        "success": True,
        "attempt_count": 3,
        "validated_routes": [
            {
                "route_id": "R1",
                "waypoints": [
                    (1, 5, 2),
                    (3, 2, 2),
                    (7, 2, 2),
                    (9, 5, 2)
                ],
                "length_m": 11.211,
                "min_clearance_m": 1.0,
                "valid": True
            },
            {
                "route_id": "R2",
                "waypoints": [
                    (1, 5, 2),
                    (3, 8, 2),
                    (7, 8, 2),
                    (9, 5, 2)
                ],
                "length_m": 11.211,
                "min_clearance_m": 1.0,
                "valid": True
            }
        ]
    }


def test_partial_when_two_distinct_routes_found(scene, agent_result):
    result = build_result(
        scene,
        "case_a",
        "Find three routes.",
        agent_result
    )

    assert result["status"] == "partial"
    assert len(result["routes"]) == 2
    assert result["recommendation"] is not None
    assert result["shortfall"]["kind"] == "budget_exhausted"


def test_infeasible_requires_proof(scene):
    agent_result = {
        "success": True,
        "attempt_count": 12,
        "validated_routes": []
    }

    result = build_result(
        scene,
        "case_c",
        "Find a route.",
        agent_result
    )

    assert result["status"] == "not_found"
    assert result["shortfall"]["kind"] == "budget_exhausted"


def test_infeasible_when_proof_is_supplied(scene):
    agent_result = {
        "success": True,
        "attempt_count": 1,
        "validated_routes": []
    }

    proof = "The obstacle wall spans the full navigable cross-section."

    result = build_result(
        scene,
        "case_c",
        "Find a route.",
        agent_result,
        infeasibility_proof=proof
    )

    assert result["status"] == "infeasible"
    assert result["shortfall"]["kind"] == "proven"


def test_error_result(scene):
    agent_result = {
        "success": False,
        "error": "Simulated LLM failure.",
        "attempt_count": 2
    }

    result = build_result(
        scene,
        "case_a",
        "Find a route.",
        agent_result
    )

    assert result["status"] == "error"
    assert result["error"]["message"] == "Simulated LLM failure."
    assert result["routes"] == []


def test_invalid_candidates_are_excluded(scene, agent_result):
    agent_result["validated_routes"].append({
        "route_id": "INVALID",
        "waypoints": [(1, 5, 2), (9, 5, 2)],
        "length_m": 8.0,
        "min_clearance_m": 0.0,
        "valid": False
    })

    result = build_result(
        scene,
        "case_a",
        "Find routes.",
        agent_result
    )

    assert all(
        route["route_id"] != "INVALID"
        for route in result["routes"]
    )


def test_no_routes_without_proof_is_not_found(scene):
    agent_result = {
        "success": True,
        "attempt_count": 12,
        "validated_routes": []
    }

    result = build_result(
        scene,
        "case_a",
        "Find a route.",
        agent_result
    )

    assert result["status"] == "not_found"
    assert result["recommendation"] is None


def test_attempt_count_is_capped_at_twelve(scene):
    agent_result = {
        "success": True,
        "attempt_count": 20,
        "validated_routes": []
    }

    result = build_result(
        scene,
        "case_a",
        "Find a route.",
        agent_result
    )

    assert result["attempt_count"] == 12

def test_case_c_is_automatically_reported_as_infeasible():
    from models.loader import load_scene
    from agent.result_builder import build_result

    scene = load_scene("datasets/case_c.json")

    agent_result = {
        "success": True,
        "validated_routes": [],
        "attempt_count": 1,
        "answer": "No valid routes found.",
    }

    result = build_result(
        scene=scene,
        scene_id="case_c",
        request="Find a route.",
        agent_result=agent_result,
    )

    assert result["status"] == "infeasible"
    assert result["shortfall"]["kind"] == "proven"
    assert "complete barrier" in result["shortfall"]["reason"]
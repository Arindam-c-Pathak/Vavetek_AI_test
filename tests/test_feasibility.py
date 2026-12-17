
from models.loader import load_scene
from navigation.feasibility import prove_infeasible


def test_case_c_has_complete_wall_proof():
    scene = load_scene("datasets/case_c.json")

    proof = prove_infeasible(scene)

    assert proof is not None
    assert "complete barrier" in proof
    assert "X-axis" in proof


def test_case_a_is_not_proven_infeasible():
    scene = load_scene("datasets/case_a.json")

    assert prove_infeasible(scene) is None


def test_case_b_is_not_proven_infeasible():
    scene = load_scene("datasets/case_b.json")

    assert prove_infeasible(scene) is None


def test_invalid_start_is_proven_infeasible():
    scene = load_scene("datasets/case_a.json")
    scene.start = (20.0, 5.0, 2.0)

    proof = prove_infeasible(scene)

    assert proof is not None
    assert "start point" in proof


def test_invalid_goal_is_proven_infeasible():
    scene = load_scene("datasets/case_a.json")
    scene.goal = (9.0, 5.0, 11.0)

    proof = prove_infeasible(scene)

    assert proof is not None
    assert "goal point" in proof


def test_direct_distance_exceeds_maximum():
    scene = load_scene("datasets/case_a.json")
    scene.max_distance = 5.0

    proof = prove_infeasible(scene)

    assert proof is not None
    assert "direct start-to-goal distance" in proof


def test_no_proof_does_not_mean_feasible():
    scene = load_scene("datasets/case_a.json")

    # The proof function is conservative. It should not claim
    # infeasibility merely because it cannot find a route itself.
    assert prove_infeasible(scene) is None


import json
from pathlib import Path

from models.scene import Scene


SESSION_VERSION = 1


def create_session(scene: Scene, scene_id: str) -> dict:
    """Create a new session from the currently loaded scene."""
    scene_data = scene.model_dump(mode="json")

    return {
        "version": SESSION_VERSION,
        "scene_id": scene_id,
        "scene": scene_data,
        "constraints": {
            "bounds": scene_data["bounds"],
            "start": scene_data["start"],
            "goal": scene_data["goal"],
            "max_altitude": scene_data["max_altitude"],
            "max_distance": scene_data["max_distance"],
            "clearance": scene_data["clearance"],
            "obstacles": scene_data["obstacles"],
            "preference": scene_data["preference"]
        },
        "last_request": None,
        "history": []
    }


def load_session(session_path: str | Path) -> dict:
    """Load and validate the basic structure of a saved session."""
    path = Path(session_path)

    with path.open("r", encoding="utf-8") as file:
        session = json.load(file)

    if not isinstance(session, dict):
        raise ValueError("Session file must contain a JSON object.")

    if session.get("version") != SESSION_VERSION:
        raise ValueError("Unsupported or missing session version.")

    if not isinstance(session.get("scene_id"), str):
        raise ValueError("Session is missing a valid scene_id.")

    if not isinstance(session.get("scene"), dict):
        raise ValueError("Session is missing its scene data.")

    if not isinstance(session.get("constraints"), dict):
        raise ValueError("Session is missing its constraints.")

    # Validate the saved scene using the same model as normal scene files.
    Scene.model_validate(session["scene"])

    if not isinstance(session.get("history"), list):
        raise ValueError("Session history must be a list.")

    return session


def save_session(session: dict, session_path: str | Path) -> Path:
    """Save a session atomically to prevent partially written files."""
    path = Path(session_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    temporary_path = path.with_suffix(path.suffix + ".tmp")

    with temporary_path.open("w", encoding="utf-8") as file:
        json.dump(
            session,
            file,
            indent=2,
            ensure_ascii=False,
            allow_nan=False
        )

    temporary_path.replace(path)

    return path


def load_or_create_session(
    session_path: str | Path,
    scene: Scene,
    scene_id: str
) -> dict:
    """
    Restore an existing session or create a new one.

    Existing session state takes precedence over the supplied scene.
    Constraint updates will be applied in a later implementation step.
    """
    path = Path(session_path)

    if path.exists():
        return load_session(path)

    return create_session(scene, scene_id)


def build_scene_from_session(session: dict) -> Scene:
    """Reconstruct a validated Scene from saved session data."""
    return Scene.model_validate(session["scene"])



def update_session_scene(
    session: dict,
    new_scene: Scene,
    new_scene_id: str,
    request: str
) -> Scene:
    """
    Switch to a new scene while retaining unchanged session
    constraints and applying explicitly requested updates.
    """
    old_constraints = session["constraints"]
    scene_data = new_scene.model_dump(mode="json")

    # Retain constraints not replaced by the new scene or request.
    preserved_fields = [
        "bounds",
        "start",
        "goal",
        "max_distance",
        "clearance",
        "preference"
    ]

    for field in preserved_fields:
        if field in old_constraints:
            scene_data[field] = old_constraints[field]

    # Obstacles always come from the newly selected scene.
    scene_data["obstacles"] = [
        obstacle.model_dump(mode="json")
        for obstacle in new_scene.obstacles
    ]

    # Apply explicitly requested altitude updates.
    import re

    altitude_match = re.search(
        r"(?:altitude|height)(?:\s+(?:of|to|at))?\s*"
        r"(\d+(?:\.\d+)?)\s*m?",
        request,
        re.IGNORECASE
    )

    if altitude_match:
        scene_data["max_altitude"] = float(
            altitude_match.group(1)
        )

    # Apply explicitly requested ranking preference.
    request_lower = request.lower()

    if any(term in request_lower for term in (
        "greatest clearance",
        "maximum clearance",
        "highest clearance",
        "most clearance"
    )):
        scene_data["preference"] = "clearance"

    elif any(term in request_lower for term in (
        "shortest route",
        "shortest path",
        "minimum distance"
    )):
        scene_data["preference"] = "shortest"

    updated_scene = Scene.model_validate(scene_data)

    session["scene_id"] = new_scene_id
    session["scene"] = updated_scene.model_dump(mode="json")
    session["constraints"] = updated_scene.model_dump(mode="json")

    return updated_scene


import json
from pathlib import Path

from models.scene import Scene


def load_scene(file_path: str | Path) -> Scene:
    """
    Load a JSON scene file and convert it into a validated Scene object.
    """

    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(
            f"Scene file not found: {file_path}"
        )

    with file_path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    return Scene.model_validate(data)

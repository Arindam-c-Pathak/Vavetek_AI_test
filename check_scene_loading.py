
from models.loader import load_scene


def main():
    scene_files = [
        "datasets/case_a.json",
        "datasets/case_b.json",
        "datasets/case_c.json"
    ]

    for file_path in scene_files:
        scene = load_scene(file_path)

        print(f"\nScene loaded: {scene.id}")
        print(f"Start: {scene.start}")
        print(f"Goal: {scene.goal}")
        print(f"Obstacles: {len(scene.obstacles)}")
        print(f"Maximum altitude: {scene.max_altitude}")
        print(f"Preference: {scene.preference}")


if __name__ == "__main__":
    main()

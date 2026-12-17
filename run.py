
import argparse
import re
import sys
from pathlib import Path

from agent.provider import create_llm_client
from agent.llm_agent import NavigationAgent
from agent.result_builder import build_result
from agent.result_writer import write_result
from agent.event_logger import EventLogger
from agent.session_manager import (
    load_or_create_session,
    load_session,
    save_session,
    build_scene_from_session,
    update_session_scene,
)
from models.loader import load_scene


PROJECT_ROOT = Path(__file__).resolve().parent


def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Autonomous 3D Navigation AI Agent"
    )

    parser.add_argument("--scene", required=True)
    parser.add_argument("--request", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--session")

    return parser.parse_args()


def resolve_path(path_string):
    path = Path(path_string)

    if not path.is_absolute():
        path = PROJECT_ROOT / path

    return path.resolve()


def resolve_requested_scene(request, current_scene_path):
    """
    Resolve references such as 'case B' to a scene file
    in the same directory as the current scene.
    """
    match = re.search(
        r"\bcase[\s_-]+([a-z0-9]+)\b",
        request,
        re.IGNORECASE
    )

    if not match:
        return current_scene_path

    case_name = match.group(1).lower()
    requested_path = (
        current_scene_path.parent / f"case_{case_name}.json"
    )

    if requested_path.exists():
        return requested_path.resolve()

    return current_scene_path


def main():
    args = parse_arguments()

    scene_path = resolve_path(args.scene)
    output_path = resolve_path(args.out)

    session_path = (
        resolve_path(args.session)
        if args.session
        else None
    )

    request = args.request.strip()

    if not request:
        print("Error: The navigation request cannot be empty.")
        return 1
    logger = EventLogger()

    logger.log(
        "run_started",
        scene_path=str(scene_path),
        output_path=str(output_path),
        session_path=str(session_path) if session_path else None,
        request=request
    )
    try:
        print("\n=== Autonomous 3D Navigation Agent ===")
        print(f"Initial scene: {scene_path}")
        print(f"Request:       {request}")
        print(f"Output:        {output_path}")

        # Step 1: Resolve and load the requested scene.
        print("\n[1/5] Loading scene...")

        if not scene_path.exists():
            raise FileNotFoundError(
                f"Scene file was not found: {scene_path}"
            )

        requested_scene_path = resolve_requested_scene(
            request,
            scene_path
        )

        if not requested_scene_path.exists():
            raise FileNotFoundError(
                f"Requested scene was not found: {requested_scene_path}"
            )

        # Check whether the request explicitly names another scene.
        explicit_scene_reference = re.search(
            r"\bcase[\s_-]+([a-z0-9]+)\b",
            request,
            re.IGNORECASE
        )

        if session_path and session_path.exists():
            session = load_session(session_path)

            if not explicit_scene_reference:
                # No scene switch requested: continue with saved scene.
                scene = build_scene_from_session(session)
                scene_id = session["scene_id"]

                scene = update_session_scene(
                    session=session,
                    new_scene=scene,
                    new_scene_id=scene_id,
                    request=request
                )

            else:
                # Explicit scene switch: load the newly requested scene.
                new_scene = load_scene(requested_scene_path)
                scene_id = requested_scene_path.stem

                scene = update_session_scene(
                    session=session,
                    new_scene=new_scene,
                    new_scene_id=scene_id,
                    request=request
                )

            save_session(session, session_path)
            print(f"Session updated: {session_path}")

        else:
            # First execution: create a new session if requested.
            scene = load_scene(requested_scene_path)
            scene_id = requested_scene_path.stem

            if session_path:
                session = load_or_create_session(
                    session_path=session_path,
                    scene=scene,
                    scene_id=scene_id
                )
                save_session(session, session_path)
                print(f"Session created: {session_path}")
            else:
                session = None

        print(f"Active scene: {scene_id}")
        print(f"Maximum altitude: {scene.max_altitude} m")
        print(f"Obstacles: {len(scene.obstacles)}")
        logger.log(
            "scene_loaded",
            scene_id=scene_id,
            max_altitude=scene.max_altitude,
            max_distance=scene.max_distance,
            clearance=scene.clearance,
            preference=scene.preference,
            obstacle_count=len(scene.obstacles)
        )

        # Step 2: Initialize the configured LLM provider.
        print("\n[2/5] Initializing LLM provider...")

        client, model = create_llm_client()

        print(f"LLM model: {model}")

        # Step 3: Run the navigation agent.
        print("\n[3/5] Running navigation agent...")

        agent = NavigationAgent(
            client=client,
            model=model,
            max_attempts=12,
            max_failed_calls=3,
            logger=logger
        )

        agent_result = agent.run(
            user_request=request,
            scene_id=scene_id
        )

        # Record the completed request.
        if session is not None:
            session["last_request"] = request

            session["history"].append({
                "request": request,
                "scene_id": scene_id
            })

            save_session(session, session_path)

            print(f"Session saved: {session_path}")

        # Step 4: Build the final structured result.
        print("\n[4/5] Building navigation result...")

        result = build_result(
            scene=scene,
            scene_id=scene_id,
            request=request,
            agent_result=agent_result
        )

        logger.log(
            "final_decision",
            scene_id=scene_id,
            status=result["status"],
            attempt_count=result["attempt_count"],
            route_count=len(result["routes"]),
            recommendation=result["recommendation"],
            shortfall=result["shortfall"]
        )

        # Step 5: Validate and save the output.
        print("\n[5/5] Validating and saving result...")

        write_result(result, output_path)
        logger.log(
            "result_saved",
            output_path=str(output_path),
            status=result["status"]
        )
        print("\n=== Execution Complete ===")
        print(f"Status:       {result['status']}")
        print(f"Attempts:     {result['attempt_count']}")
        print(f"Valid routes: {len(result['routes'])}")
        print(f"Saved to:     {output_path}")
        
        return 0
    except Exception as exc:
        logger.log(
            "run_failed",
            error_type=type(exc).__name__,
            error=str(exc)
        )

        print("\n=== Execution Failed ===")
        print(f"{type(exc).__name__}: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())

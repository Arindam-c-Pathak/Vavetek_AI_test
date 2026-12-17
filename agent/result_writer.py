
import json
from pathlib import Path

from jsonschema import Draft202012Validator


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SCHEMA_PATH = PROJECT_ROOT / "schema" / "result.schema.json"


def validate_result(result, schema_path=DEFAULT_SCHEMA_PATH):
    """
    Validate a result dictionary against the project's JSON schema.
    Raises jsonschema.ValidationError if the result is invalid.
    """
    schema_path = Path(schema_path)

    with schema_path.open("r", encoding="utf-8") as file:
        schema = json.load(file)

    validator = Draft202012Validator(schema)
    errors = sorted(
        validator.iter_errors(result),
        key=lambda error: list(error.absolute_path)
    )

    if errors:
        messages = [
            f"{list(error.absolute_path)}: {error.message}"
            for error in errors
        ]
        raise ValueError(
            "Result JSON failed schema validation:\n"
            + "\n".join(messages)
        )

    return True


def write_result(result, output_path, schema_path=DEFAULT_SCHEMA_PATH):
    """
    Validate the result and write it as formatted JSON.
    The output file is only replaced after validation succeeds.
    """
    validate_result(result, schema_path)

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    temporary_path = output_path.with_suffix(
        output_path.suffix + ".tmp"
    )

    try:
        with temporary_path.open("w", encoding="utf-8") as file:
            json.dump(
                result,
                file,
                indent=2,
                ensure_ascii=False,
                allow_nan=False
            )
            file.write("\n")

        temporary_path.replace(output_path)

    finally:
        if temporary_path.exists():
            temporary_path.unlink()

    return output_path

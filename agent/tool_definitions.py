
NAVIGATION_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "generate_routes",
            "description": (
                "Generate up to three candidate routes for a scene. "
                "Use this when the user requests route planning or "
                "when replanning is necessary."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "scene_id": {
                        "type": "string",
                        "description": "Scene identifier, such as case_a."
                    },
                    "max_routes": {
                        "type": "integer",
                        "minimum": 1,
                        "maximum": 3
                    },
                    "max_attempts": {
                        "type": "integer",
                        "minimum": 1,
                        "maximum": 12
                    }
                },
                "required": ["scene_id"],
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "validate_route",
            "description": (
                "Independently validate a proposed route against "
                "a scene. Use this to verify candidate routes."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "scene_id": {
                        "type": "string"
                    },
                    "waypoints": {
                        "type": "array",
                        "items": {
                            "type": "array",
                            "items": {"type": "number"},
                            "minItems": 3,
                            "maxItems": 3
                        }
                    }
                },
                "required": ["scene_id", "waypoints"],
                "additionalProperties": False
            }
        }
    }
]

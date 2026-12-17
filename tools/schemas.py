
from pydantic import BaseModel, ConfigDict, Field

from models.scene import Vector3


class ToolSchema(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        allow_inf_nan=False
    )


class GenerateRoutesInput(ToolSchema):
    scene_id: str
    max_routes: int = Field(default=3, ge=1, le=3)
    max_attempts: int = Field(default=12, ge=1, le=12)


class ValidateRouteInput(ToolSchema):
    scene_id: str
    waypoints: list[Vector3]


class RouteCandidate(ToolSchema):
    route_id: str
    waypoints: list[Vector3]
    length_m: float
    min_clearance_m: float | None


class GenerateRoutesOutput(ToolSchema):
    scene_id: str
    routes: list[RouteCandidate]
    route_count: int


class ValidateRouteOutput(ToolSchema):
    valid: bool
    errors: list[str]
    length_m: float
    min_clearance_m: float | None

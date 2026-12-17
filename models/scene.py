
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


# Represents a 3D coordinate
Vector3 = tuple[float, float, float]


# Represents the operating boundaries
class Bounds(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    min: Vector3
    max: Vector3

    @model_validator(mode="after")
    def validate_bounds(self):
        for axis in range(3):
            if self.min[axis] > self.max[axis]:
                raise ValueError(
                    "Minimum boundary cannot exceed maximum boundary"
                )
        return self


# Represents an axis-aligned obstacle
class Obstacle(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    id: str
    min: Vector3
    max: Vector3

    @model_validator(mode="after")
    def validate_obstacle(self):
        if not self.id.strip():
            raise ValueError("Obstacle ID cannot be empty")

        for axis in range(3):
            if self.min[axis] > self.max[axis]:
                raise ValueError(
                    f"Invalid obstacle boundaries for axis {axis}"
                )
        return self


# Represents an entire navigation scene
class Scene(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    id: str
    bounds: Bounds
    start: Vector3
    goal: Vector3

    max_altitude: float = Field(ge=0)
    max_distance: float = Field(gt=0)
    clearance: float = Field(ge=0)

    obstacles: list[Obstacle]

    preference: Literal["shortest", "clearance"] = "shortest"

    @model_validator(mode="after")
    def validate_scene(self):
        if not self.id.strip():
            raise ValueError("Scene ID cannot be empty")

        obstacle_ids = [obstacle.id for obstacle in self.obstacles]

        if len(obstacle_ids) != len(set(obstacle_ids)):
            raise ValueError("Obstacle IDs must be unique")

        return self

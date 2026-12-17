
import pytest

from models.scene import Obstacle

from navigation.geometry import (
    distance_3d,
    segment_length,
    point_box_distance,
    segment_box_distance
)


obstacle = Obstacle(
    id="O1",
    min=(4, 3, 0),
    max=(6, 7, 5)
)


def test_distance_3d():
    assert distance_3d(
        (0, 0, 0),
        (3, 4, 0)
    ) == pytest.approx(5.0)


def test_segment_length():
    assert segment_length(
        (1, 5, 2),
        (9, 5, 2)
    ) == pytest.approx(8.0)


def test_point_inside_box():
    assert point_box_distance(
        (5, 5, 2),
        obstacle
    ) == pytest.approx(0.0)


def test_point_outside_box():
    assert point_box_distance(
        (5, 8, 2),
        obstacle
    ) == pytest.approx(1.0)


def test_segment_crossing_box():
    assert segment_box_distance(
        (1, 5, 2),
        (9, 5, 2),
        obstacle
    ) == pytest.approx(0.0)


def test_segment_with_clearance():
    assert segment_box_distance(
        (1, 8, 2),
        (9, 8, 2),
        obstacle
    ) == pytest.approx(1.0)


def test_segment_above_box():
    assert segment_box_distance(
        (1, 5, 6),
        (9, 5, 6),
        obstacle
    ) == pytest.approx(1.0)

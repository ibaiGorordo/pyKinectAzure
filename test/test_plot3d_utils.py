from pathlib import Path
import sys
import time
from unittest.mock import patch

import numpy as np
import pytest

o3d = pytest.importorskip("open3d")

REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if REPO_ROOT not in sys.path:
	sys.path.insert(0, REPO_ROOT)
from examples.utils import Open3dVisualizer


def _make_visualizer():
	with patch.object(o3d.visualization, "Visualizer") as mock_vis_cls:
		visualizer = Open3dVisualizer()
		return visualizer, mock_vis_cls.return_value


def test_open3d_visualizer_update_transforms_points_and_colors():
	visualizer, mock_vis = _make_visualizer()
	points_int16 = np.array([[100, 200, 300], [-50, 0, 1500]], dtype=np.int16)
	bgra_image = np.array([[[10, 20, 30, 255], [40, 50, 60, 255]]], dtype=np.uint8)

	visualizer(points_int16, bgra_image)

	expected_points = np.array([[100.0, -200.0, -300.0], [-50.0, 0.0, -1500.0]])
	expected_colors = np.array([[30, 20, 10], [60, 50, 40]], dtype=np.float64) / 255.0

	np.testing.assert_allclose(np.asarray(visualizer.point_cloud.points), expected_points)
	np.testing.assert_allclose(np.asarray(visualizer.point_cloud.colors), expected_colors)
	assert visualizer.o3d_started is True
	mock_vis.add_geometry.assert_called_once_with(visualizer.point_cloud)
	mock_vis.update_geometry.assert_not_called()

	empty_points = np.empty((0, 3), dtype=np.int16)
	visualizer(empty_points)

	assert np.asarray(visualizer.point_cloud.points).shape == (0, 3)
	mock_vis.update_geometry.assert_called_once_with(visualizer.point_cloud)


def test_open3d_visualizer_int16_avoids_slow_vector3d_conversion():
	visualizer, _ = _make_visualizer()
	points_int16 = np.arange(512 * 512 * 3, dtype=np.int16).reshape(-1, 3)
	points_float64 = points_int16.astype(np.float64)

	# Warm up Open3D internal state before timing.
	visualizer.update(points_float64)

	def best_elapsed(points):
		timings = []
		for _ in range(2):
			start = time.perf_counter()
			visualizer.update(points)
			timings.append(time.perf_counter() - start)
		return min(timings)

	float64_elapsed = best_elapsed(points_float64)
	int16_elapsed = best_elapsed(points_int16)

	assert int16_elapsed <= float64_elapsed * 5.0, (
		f"int16 update ({int16_elapsed:.4f}s) was disproportionately slower than "
		f"float64 update ({float64_elapsed:.4f}s)"
	)

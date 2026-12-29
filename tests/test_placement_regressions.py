import unittest
from argparse import Namespace
from unittest.mock import patch

import numpy as np

import configure_modes
from cocbot import (
    Grid,
    get_device,
    load_cfg,
    placement_batch_limit,
    placement_batch_delay_ms,
    placement_attempt_limit,
    placement_points,
    retry_offsets_for_layout,
    retry_offsets_for_item,
    is_decoration_tail,
    next_tier_scan_start,
    requires_single_verify,
    reachable,
    should_dismiss_wall_popup,
    scroll_tray,
    unconfirmed_batch_items,
    wall_drop_confirmed,
)


class FakeGrid:
    def to_screen(self, x, y):
        return np.array([2 * x + 3 * y, 3 * x + 4 * y], dtype=float)


class PlacementRegressionTests(unittest.TestCase):
    def test_even_footprint_drop_accounts_for_game_anchor(self):
        grid = FakeGrid()
        tile, drag = placement_points(grid, 20, 20, 4, (5, 7))
        self.assertTrue(np.allclose(drag - tile, (7.5, 10.5)))
        _, odd_drag = placement_points(grid, 20, 20, 3, (5, 7))
        self.assertTrue(np.allclose(odd_drag - grid.to_screen(20, 20), (5, 7)))

    def test_large_and_bottom_buildings_are_single_verified(self):
        self.assertTrue(requires_single_verify("army", 4, 600, 610))
        self.assertTrue(requires_single_verify("army", 3, 690, 705))
        self.assertTrue(requires_single_verify("wall", 1, 900, 910))

    def test_bottom_corner_hero_hall_is_reachable_without_wall_popup_dismissal(self):
        cfg = load_cfg()
        grid = Grid(cfg["views"]["A"], cfg["orientation"])
        tile, drag = placement_points(grid, 42, 42, 4, cfg["drop_offset"])

        self.assertTrue(reachable(cfg, tile, (1240, 2772, 3)))
        self.assertTrue(reachable(cfg, drag, (1240, 2772, 3)))
        self.assertTrue(requires_single_verify("army", 4, tile[1], drag[1]))
        self.assertFalse(should_dismiss_wall_popup("army", drag[1]))

    def test_wall_batches_are_capped_and_each_drop_uses_map_confirmation(self):
        self.assertEqual(placement_batch_limit(True, {"wall_drag_batch": 16}), 10)
        self.assertEqual(placement_batch_limit(True, {"wall_drag_batch": 1}), 1)
        self.assertGreater(placement_batch_limit(False, {"stack_drag_batch": 4}), 1)
        self.assertTrue(wall_drop_confirmed(5.0, 7.0))
        self.assertFalse(wall_drop_confirmed(3.0, 7.0))
        self.assertTrue(requires_single_verify("wall", 1, 720, 750))
        self.assertFalse(requires_single_verify("wall", 1, 500, 550))
        self.assertFalse(should_dismiss_wall_popup("army", 820))
        self.assertTrue(should_dismiss_wall_popup("wall", 750))

    def test_trap_batches_wait_for_drop_processing_and_retries_keep_layout_cell(self):
        self.assertEqual(placement_batch_delay_ms("trap", {"drag_between_ms": 35}), 150)
        self.assertEqual(placement_batch_delay_ms("trap", {"drag_between_ms": 220}), 220)
        self.assertEqual(placement_batch_delay_ms("army", {"drag_between_ms": 35}), 35)
        self.assertEqual(placement_attempt_limit("trap", 2), 1)
        self.assertEqual(placement_attempt_limit("wall", 2), 1)
        self.assertEqual(placement_attempt_limit("army", 2), 3)

        trap = {"category": "trap", "defId": "bomb", "x": 10, "y": 10, "size": 1}
        offsets = [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)]
        self.assertEqual(retry_offsets_for_item(trap, [trap], offsets), [(0, 0)])

    def test_partial_batch_failures_leave_the_batch_for_retry_once(self):
        first = {"defId": "spring-trap", "x": 10, "y": 10}
        second = {"defId": "spring-trap", "x": 12, "y": 10}
        candidates = [(first, (None, None)), (second, (None, None))]
        self.assertEqual(unconfirmed_batch_items(candidates, [first]), [second])

    def test_mock_placement_ignores_live_device_drop_offset(self):
        cfg = load_cfg()
        cfg["drop_offset"] = [-120, 22]
        get_device(
            Namespace(mock=True),
            cfg,
            {"items": [{"defId": "bomb", "size": 1}]},
        )
        self.assertEqual(cfg["drop_offset"], [0.0, 0.0])

    def test_retry_skips_neighbor_tiles_occupied_by_planned_footprints(self):
        item = {"defId": "building", "x": 10, "y": 10, "size": 3}
        wall = {"defId": "wall", "x": 13, "y": 11, "size": 1}
        tesla = {"defId": "hidden-tesla", "x": 9, "y": 13, "size": 2}
        offsets = [(0, 0), (1, 0), (0, 1), (-1, 0), (0, -1), (1, 1)]

        self.assertEqual(
            retry_offsets_for_layout(item, [item, wall, tesla], offsets),
            [(0, 0), (-1, 0), (0, -1)],
        )

    def test_one_decoration_like_page_stops_rightward_sweep(self):
        self.assertTrue(is_decoration_tail([]))
        self.assertTrue(is_decoration_tail([{"defId": "one-known-item"}]))
        self.assertFalse(is_decoration_tail([{"defId": "first"}, {"defId": "second"}]))

    def test_next_tier_sweeps_back_from_right_tail_without_reset(self):
        self.assertEqual(next_tier_scan_start("right"), ("left", False))
        self.assertEqual(next_tier_scan_start("left"), ("right", False))
        self.assertEqual(next_tier_scan_start(None), ("right", True))

    def test_tray_swipe_keeps_gesture_duration_and_uses_short_settle(self):
        class FakeDevice:
            def __init__(self):
                self.swipes = []

            def swipe(self, *args):
                self.swipes.append(args)

        device = FakeDevice()
        cfg = {
            "tray": {
                "slot1": [100, 800],
                "slot2": [200, 800],
                "slots": 11,
                "scroll_slots": 6,
                "scroll_ms": 450,
                "scroll_settle_ms": 150,
            }
        }
        with patch("cocbot.time.sleep") as sleep:
            scroll_tray(device, cfg, "right")

        self.assertEqual(len(device.swipes), 1)
        self.assertEqual(device.swipes[0][-1], 450)
        sleep.assert_called_once_with(0.15)

    def test_configure_plan_covers_all_multi_state_and_directional_buildings(self):
        items = []
        for def_id in sorted(configure_modes.CONFIGURABLE_IDS):
            item = {"defId": def_id, "x": 1, "y": 2, "cx": 1.5, "cy": 2.5, "size": 1}
            if def_id in configure_modes.DIRECTIONAL_IDS:
                item["facing"] = 359
            else:
                item["mode"] = next(iter(configure_modes.MODE_ALIASES[def_id]))
            items.append(item)
        plan = configure_modes.build_configure_plan({"items": items})
        self.assertEqual({entry["defId"] for entry in plan}, configure_modes.CONFIGURABLE_IDS)
        directions = {entry["defId"]: entry["angle"] for entry in plan if entry["kind"] == "direction"}
        self.assertEqual(directions["air-sweeper"], 0)
        self.assertEqual(directions["firespitter"], 0)

    def test_town_hall_popup_uses_label_bounds_not_assumed_card_order(self):
        rows = [
            {"text": "Archer Hall", "bbox": [0.1, 0.2, 0.2, 0.1]},
            {"text": "Wizard Hall", "bbox": [0.6, 0.3, 0.2, 0.1]},
        ]
        row, label = configure_modes._town_hall_choice_rows(rows, "wizard")
        self.assertEqual(label, "wizard hall")
        self.assertEqual(configure_modes._ocr_row_center(row, (100, 50), (1000, 400)), (800, 190))
        self.assertIsNone(configure_modes._ocr_row_center({"text": "Wizard Hall"}, (0, 0), (1, 1)))

    def test_town_hall_popup_retries_larger_ocr_crop(self):
        image = np.zeros((1240, 2772, 3), dtype=np.uint8)
        row = {"text": "Archer Hall", "bbox": [0.1, 0.2, 0.2, 0.1]}
        with patch("configure_modes._ocr_rows", side_effect=[[], [row]]) as ocr_rows:
            point, label, rows = configure_modes._town_hall_popup_choice(image, "archer")

        self.assertEqual(label, "archer hall")
        self.assertEqual(rows, [row])
        self.assertIsNotNone(point)
        self.assertEqual(ocr_rows.call_count, 2)
        self.assertEqual(ocr_rows.call_args_list[1].kwargs["upscale"], 3)

    def test_direction_configuration_uses_head_blower_sprite_orientation(self):
        class FakeDevice:
            def __init__(self):
                self.taps = []

            def screenshot(self):
                return np.zeros((200, 300, 3), dtype=np.uint8)

            def tap(self, x, y, settle_ms=None):
                self.taps.append((x, y, settle_ms))

        device = FakeDevice()
        entry = {}
        orientations = iter([(45, 0.9), (90, 0.9), (135, 0.9), (180, 0.9), (225, 0.9)])
        with (
            patch("configure_modes._tap_deselect"),
            patch("configure_modes._sxy", return_value=(8, 9)),
            patch("configure_modes._read_action_buttons", return_value=("remove", "rotate")),
            patch("configure_modes._detect_facing_angle", side_effect=lambda *args: next(orientations)),
        ):
            configure_modes._configure_direction(
                device,
                (200, 300, 3),
                np.array([100, 100]),
                12,
                {"defId": "air-sweeper", "angle": 225, "step": 45},
                entry,
            )

        self.assertEqual(entry["status"], "rotated")
        self.assertEqual(entry["marker_after"], 225)
        self.assertEqual(entry["taps"], 4)
        self.assertEqual(len(device.taps), 5)

    def test_direction_template_matching_ignores_nonfinite_scores(self):
        scores = np.array([[float("nan"), float("inf"), float("-inf"), 0.42]])
        self.assertAlmostEqual(configure_modes._finite_match_score(scores), 0.42)

    def test_bad_direction_values_are_ignored_and_rotation_is_fallback(self):
        item = {
            "defId": "firespitter", "x": 1, "y": 2, "cx": 2.5, "cy": 3.5,
            "size": 3, "facing": float("nan"), "rotation": 180,
        }
        plan = configure_modes.build_configure_plan({"items": [item]})
        self.assertEqual(plan[0]["angle"], 180)


if __name__ == "__main__":
    unittest.main()

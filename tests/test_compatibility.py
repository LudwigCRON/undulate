#!/usr/bin/env python3
# coding: utf-8

import importlib
import unittest

from undulate.bricks.generic import BrickFactory
from undulate.renderers.svgrenderer import SvgRenderer


class TestClockCompatibility(unittest.TestCase):
    """Verify WaveDrom compatibility for clock transitions and arrow bricks."""

    @classmethod
    def setUpClass(cls) -> None:
        if "p" not in BrickFactory.funcs:
            for module in [
                "undulate.bricks.digital",
                "undulate.bricks.analogue",
                "undulate.bricks.shape",
            ]:
                importlib.import_module(module).initialize()
        cls.renderer = SvgRenderer()

    def test_clock_pair_continuity(self) -> None:
        """Adjacent clock bricks must connect without vertical stubs or jumps."""
        for prev_sym in "pnlh":
            for next_sym in "pnlh":
                wave = prev_sym + next_sym
                bricks = self.renderer._reduce_wavelane("t", wave, [], width=40)
                self.assertEqual(len(bricks), 2, wave)
                end_y = bricks[0].paths[0].object[-1].y
                start_y = bricks[1].paths[0].object[0].y
                self.assertEqual(
                    end_y,
                    start_y,
                    f"Discontinuity in {wave!r}: end_y={end_y}, start_y={start_y}",
                )

    def test_clock_to_level_continuity(self) -> None:
        """Clock bricks must end at their true logic level before 0/1 bricks."""
        for clock_sym, level_sym, expected_y in [("p", "0", 20.0), ("n", "1", 0.0)]:
            wave = clock_sym + level_sym
            bricks = self.renderer._reduce_wavelane("t", wave, [], width=40)
            self.assertEqual(bricks[0].paths[0].object[-1].y, expected_y, wave)
            self.assertEqual(bricks[1].paths[0].object[0].y, expected_y, wave)

    def test_clock_arrow_visibility(self) -> None:
        """Arrow bricks (N, P, L, H) must only draw arrows on real edges."""
        cases = [
            ("N", 1),
            ("lN", 0),
            ("pN", 0),
            ("hN", 1),
            ("nN", 1),
            ("0N", 0),
            ("1N", 1),
            ("P", 1),
            ("hP", 0),
            ("nP", 0),
            ("lP", 1),
            ("pP", 1),
            ("1P", 0),
            ("0P", 1),
            ("L", 0),
            ("pL", 0),
            ("lL", 0),
            ("hL", 1),
            ("H", 0),
            ("nH", 0),
            ("hH", 0),
            ("lH", 1),
        ]
        for wave, expected_arrows in cases:
            bricks = self.renderer._reduce_wavelane(
                "t", wave, [], width=len(wave) * 20
            )
            self.assertEqual(
                len(bricks[-1].arrows),
                expected_arrows,
                f"Unexpected arrow count for {wave!r}",
            )

    def test_clock_arrow_slewing_position(self) -> None:
        """Sloped clock edges must center their arrow at the edge midpoint."""
        for wave in ["hN", "1N", "lP", "0P"]:
            bricks = self.renderer._reduce_wavelane(
                "t", wave, [], width=40, slewing=4
            )
            self.assertEqual(len(bricks[1].arrows), 1, wave)
            self.assertAlmostEqual(bricks[1].arrows[0].object.x, 2.0, places=6)

    def test_data_to_space_end_transition(self) -> None:
        """Data followed by space must suppress the end transition on the data brick."""
        bricks = self.renderer._reduce_wavelane("t", "= ", [], width=40)
        self.assertTrue(bricks[0].ignore_end_transition)
        self.assertEqual(len(bricks[0].paths), 2)

    def test_level_unknown_data_transition_only(self) -> None:
        """0x= and 1x= must apply transition_only to the intermediate x brick."""
        for wave, expected_last_y in [("0x=", 20.0), ("1x=", 0.0)]:
            bricks = self.renderer._reduce_wavelane("t", wave, [], width=60)
            self.assertTrue(bricks[1].args.get("transition_only"), wave)
            self.assertEqual(bricks[1].last_y, expected_last_y, wave)
            self.assertEqual(
                bricks[1].paths[0].object[3].y,
                bricks[1].height - expected_last_y,
                wave,
            )

    def test_identical_consecutive_data_merge(self) -> None:
        """Adjacent identical data bricks with the same data must suppress inner edges."""
        bricks = self.renderer._reduce_wavelane(
            "t", "33", [], width=40, data=["A", "A"]
        )
        self.assertTrue(bricks[0].ignore_end_transition)
        self.assertTrue(bricks[1].ignore_start_transition)
        self.assertEqual(len(bricks[1].texts), 0)

    def test_data_to_level_first_y(self) -> None:
        """Data followed by 0 or 1 must propagate first_y to the data brick."""
        for wave, expected_y in [("=0", 20.0), ("=1", 0.0)]:
            bricks = self.renderer._reduce_wavelane("t", wave, [], width=40)
            self.assertEqual(bricks[0].first_y, expected_y, wave)
            self.assertEqual(bricks[0].paths[0].object[2].y, expected_y, wave)

    def test_gap_layout_no_drift_and_repeat(self) -> None:
        """Gap must overlay without advancing layout position even when scaled."""
        # Test repeat after gap on clock and non-clock signals
        clk_bricks = self.renderer._reduce_wavelane("t", "p|.p", [], width=80)
        self.assertEqual([b.symbol for b in clk_bricks], ["p", "p", "|", "p", "p"])

        lvl_bricks = self.renderer._reduce_wavelane("t", "0|.1", [], width=80)
        self.assertEqual([b.symbol for b in lvl_bricks], ["0", "|", "1"])
        self.assertEqual(lvl_bricks[0].width, 60.0)

        # Test layout position with period=2 (brick.width != unscaled brick_width)
        svg = self.renderer.wavelane("t", "0|1", width=120, period=2)
        self.assertIn('data-symbol="1"  transform="translate(80.000000, 0.000000)"', svg)

    def test_up_first_y_and_slope(self) -> None:
        """Up (u) must set first_y=0.0 so its slewing slope matches Down (d)."""
        up_bricks = self.renderer._reduce_wavelane("t", "0u", [], width=40, slewing=4)
        down_bricks = self.renderer._reduce_wavelane("t", "1d", [], width=40, slewing=4)
        self.assertEqual(up_bricks[1].first_y, 0.0)
        self.assertEqual(up_bricks[1].dt, down_bricks[1].dt)
        self.assertAlmostEqual(up_bricks[1].dt, 4.0, places=6)


if __name__ == "__main__":
    unittest.main(verbosity=2)

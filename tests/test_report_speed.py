import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from report_speed import round_values, summarize, table


def run(step, model="best_512_fp32", tracking=True):
    return {"model": model, "tracking": tracking, "start_ms": [step * i for i in range(11)],
            "detect_ms": [step - 10] * 11, "track_ms": [1] * 11, "objects": [4] * 11,
            "battery_celsius": 31.0, "thermal_status": 0}


def test_fps_counts_intervals_and_latency_includes_tracking():
    values = round_values(run(100))
    assert values["fps"] == pytest.approx(10)
    assert values["median_ms"] == values["p95_ms"] == 91


def test_p95_shows_slow_frames_that_the_median_hides():
    slow = run(100)
    slow["detect_ms"][-1] = 300
    values = round_values(slow)
    assert values["median_ms"] == 91
    assert values["p95_ms"] == pytest.approx(196)


def test_summary_takes_the_median_round_and_sorts_by_fps():
    rounds = [[run(100), run(200, "best_640_int8", False)], [run(50), run(200, "best_640_int8", False)],
              [run(125), run(200, "best_640_int8", False)]]
    fast, slow = summarize(rounds)
    assert (fast["imgsz"], fast["precision"], fast["tracking"], fast["fps"]) == (512, "fp32", True, 10)
    assert [r["round"] for r in fast["rounds"]] == [1, 2, 3]
    assert (slow["imgsz"], slow["precision"], slow["fps"]) == (640, "int8", 5)


def test_table_uses_decimal_commas():
    row = table(summarize([[run(100)]] * 3)).splitlines()[2]
    assert row == "| 512 | FP32 | da | 10,0 | 10,0 / 10,0 / 10,0 | 91,0 | 91,0 |"

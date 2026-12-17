"""Write the rule numbers the dashboard quotes to web/src/rules.json, so its text never drifts from config.

    PYTHONPATH=src python scripts/export_rules.py

tests/test_export_rules.py fails if the committed file no longer matches config.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from common import config

OUT = Path(__file__).resolve().parent.parent / "web" / "src" / "rules.json"


def rules() -> dict:
    return {
        "offset_clear_c": config.OFFSET_CLEAR_C,
        "clear_wind_ms": config.CLEAR_WIND_MS,
        "clear_cloud_pct": config.CLEAR_CLOUD_PCT,
        "cold_hours": config.COLD_HOURS,
        "not_sure_spread_c": config.NOT_SURE_SPREAD_C,
        "max_run_age_h": config.MAX_RUN_AGE_H,
        "max_alerts_per_night": config.MAX_ALERTS_PER_NIGHT,
        "max_alerts_per_week": config.MAX_ALERTS_PER_WEEK,
        "model_bias_c": dict(config.MODEL_BIAS_C),
    }


def render() -> str:
    return json.dumps(rules(), indent=2) + "\n"


def main() -> int:
    OUT.write_text(render())
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

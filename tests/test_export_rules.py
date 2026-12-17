import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load():
    spec = importlib.util.spec_from_file_location("export_rules", ROOT / "scripts" / "export_rules.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_dashboard_rule_numbers_match_config():
    mod = load()
    assert (ROOT / "web" / "src" / "rules.json").read_text() == mod.render(), (
        "web/src/rules.json is stale: run PYTHONPATH=src python scripts/export_rules.py"
    )

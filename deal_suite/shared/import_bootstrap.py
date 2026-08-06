"""Register legacy `logic` / `config` packages for unmodified model code."""

from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path

_SUITE_ROOT = Path(__file__).resolve().parent.parent

_COLLIDING_MODULES = ("export", "formatters", "validators", "config", "football_field")


def _clear_colliding_modules() -> None:
    for mod in _COLLIDING_MODULES:
        sys.modules.pop(mod, None)


def _clear_logic_modules() -> None:
    to_remove = [k for k in sys.modules if k == "logic" or k.startswith("logic.")]
    for key in to_remove:
        del sys.modules[key]
    _clear_colliding_modules()
    if "config" in sys.modules:
        del sys.modules["config"]


def _load_config_module(config_path: Path) -> types.ModuleType:
    spec = importlib.util.spec_from_file_location("config", config_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load config from {config_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules["config"] = module
    spec.loader.exec_module(module)
    return module


def setup_ma_imports() -> None:
    """Point `logic.*` imports at ma_analyzer modules."""
    _clear_logic_modules()
    ma_path = str(_SUITE_ROOT / "logic" / "ma_analyzer")
    sys.path = [p for p in sys.path if p != ma_path]
    sys.path.insert(0, ma_path)
    logic_pkg = types.ModuleType("logic")
    logic_pkg.__path__ = [ma_path]
    logic_pkg.__package__ = "logic"
    sys.modules["logic"] = logic_pkg


def setup_dcf_imports() -> None:
    """Point `logic.*` and `config` imports at dcf_comps modules."""
    _clear_logic_modules()
    dcf_root = _SUITE_ROOT / "logic" / "dcf_comps"
    dcf_path = str(dcf_root)
    sys.path = [p for p in sys.path if p != dcf_path]
    sys.path.insert(0, dcf_path)
    _load_config_module(dcf_root / "config.py")
    logic_pkg = types.ModuleType("logic")
    logic_pkg.__path__ = [dcf_path]
    logic_pkg.__package__ = "logic"
    sys.modules["logic"] = logic_pkg


def setup_lbo_imports() -> None:
    """Restore the real `logic` package so `logic.lbo` imports resolve."""
    _clear_logic_modules()

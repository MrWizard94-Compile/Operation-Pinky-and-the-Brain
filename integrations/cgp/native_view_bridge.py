"""Compatibility entry point for the CMSP graph provider."""
from pathlib import Path
from runpy import run_path

_provider = run_path(str(Path(__file__).resolve().parents[1] / "cmsp" / "native_view_bridge.py"))
globals().update({key: value for key, value in _provider.items() if not key.startswith("_")})

if __name__ == "__main__":
    main()

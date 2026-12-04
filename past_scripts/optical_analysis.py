"""Run the shared optical analysis with the December spark detector."""

from pathlib import Path
import runpy
import sys


if __name__ == "__main__":
    # The fit stage runs from the selected blackbox directory.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    runpy.run_path(str(Path.cwd() / "optical-analysis.py"), run_name="__main__")

"""Run a module or script at the lowest priority on at most half of the CPU, without the GPU.

    python scripts/quiet.py -m pytest -q
"""
import runpy
import sys

sys.path.insert(0, ".")
from partcam.cpu import be_nice

be_nice()
sys.argv = sys.argv[1:]
if sys.argv[0] == "-m":
    sys.argv = sys.argv[1:]
    runpy.run_module(sys.argv[0], run_name="__main__", alter_sys=True)
else:
    runpy.run_path(sys.argv[0], run_name="__main__")

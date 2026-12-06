"""Shared paths for the pipeline walkthrough scripts. Everything is relative to this folder."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
OUT = HERE / "out"; OUT.mkdir(exist_ok=True)
ZIF8_CIF = REPO / "code" / "morphology" / "steps1_8_check" / "input_cifs" / "ZIF-8.cif"
OTHER_CIFS = REPO / "code" / "morphology" / "chgnet_wulff" / "example_inputs"
sys.path.insert(0, str(HERE))      # mofwulff.py (the module of the v6 screen notebooks) and dft_atom.py

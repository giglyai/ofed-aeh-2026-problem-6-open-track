import sys, pathlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "common"))  # in the OfEd repo
sys.path.insert(0, str(HERE.parent / "common"))  # in a starter repo or zip
import ofed_eval
ofed_eval.main(HERE.parent)

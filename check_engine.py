"""Fail if the installed engine is not the recipe's, or one of its native kernels does not load."""
import sys

from omlx import affine4
from omlx.custom_kernels import native_kernel_status

missing = [name for name, state in native_kernel_status().items() if not state["available"]]
if missing:
    sys.exit(f"native kernels that do not load: {missing}")
if not hasattr(affine4.Affine4KVCache, "final_layer"):
    sys.exit("this is a stock oMLX, not the recipe's engine")
print("engine ok")

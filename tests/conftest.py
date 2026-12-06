"""Load the standalone model and HAP modules without importing HA lifecycle code."""

import sys
import types
from pathlib import Path

# Keep the real HA package namespace untouched. Relative imports resolve here.
package = types.ModuleType("mg_under_test")
package.__path__ = [str(Path(__file__).resolve().parents[1] / "custom_components" / "homekit_multi_gang")]
sys.modules[package.__name__] = package

"""The panel's request keys must bind to the engine functions it calls.

A stray key in the shared dict killed every text-to-image job with
"generate_image() got an unexpected keyword argument 'method'", and nothing caught
it because the dict is splatted with ** and only fails at run time, inside a thread,
where the traceback goes to a label instead of a test.
"""
import ast
import inspect
import unittest
from pathlib import Path

import ttv.image.image_engine as image_engine

PANEL = Path(__file__).resolve().parent.parent / "src/ttv/image/image_panel.py"


def shared_keys() -> list[str]:
    """Every string key in the dict literal the panel builds for a job."""
    tree = ast.parse(PANEL.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Dict):
            keys = [k.value for k in node.value.keys
                    if isinstance(k, ast.Constant) and isinstance(k.value, str)]
            if "scheduler" in keys and "max_edge" in keys:
                return keys
    raise AssertionError("could not find the shared request dictionary in image_panel.py")


class RequestBindsTest(unittest.TestCase):
    def bind(self, function) -> None:
        parameters = inspect.signature(function).parameters
        unknown = [key for key in shared_keys() if key not in parameters]
        self.assertEqual(unknown, [],
                         f"{function.__name__} would reject {unknown} at run time")

    def test_a_text_to_image_job_binds(self):
        self.bind(image_engine.generate_image)

    def test_an_unremembering_job_binds(self):
        self.bind(image_engine.unremember_image)

    def test_unremember_only_extras_are_accepted(self):
        # These are added at the call site, not in the shared dict; they must exist.
        parameters = inspect.signature(image_engine.unremember_image).parameters
        for key in ("method", "depth"):
            self.assertIn(key, parameters)
        self.assertNotIn("method", inspect.signature(image_engine.generate_image).parameters)


if __name__ == "__main__":
    unittest.main()

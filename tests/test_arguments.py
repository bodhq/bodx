"""vyber ciloveho bodu bez nacteni nebo spusteni modulu"""

import io
import os
import sys
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest.mock import patch

from bodx.arguments import arguments


class TargetArguments(unittest.TestCase):
    def test_explicit_target_wins(self):
        with (
            patch.dict(os.environ, {"BODX_AGAINST": "local"}),
            patch.object(sys, "argv", ["bodx", "check", "demo", "--against", "other"]),
        ):
            self.assertEqual(arguments().against, Path("other"))

    def test_workspace_default_is_a_path(self):
        with (
            patch.dict(os.environ, {"BODX_AGAINST": "my workspace"}),
            patch.object(sys, "argv", ["bodx", "dev", "demo"]),
        ):
            self.assertEqual(arguments().against, Path("my workspace"))

    def test_standalone_still_requires_a_target(self):
        with (
            patch.dict(os.environ, {}, clear=True),
            patch.object(sys, "argv", ["bodx", "check", "demo"]),
            redirect_stderr(io.StringIO()),
            self.assertRaises(SystemExit) as result,
        ):
            arguments()
        self.assertEqual(result.exception.code, 2)

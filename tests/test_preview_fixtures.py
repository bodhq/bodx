import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from bodx.modules import Module
from bodx.preview import preview
from bodx.preview_fixtures import fixtures


class PreviewData(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.source = self.root / "preview/api.json"
        self.source.parent.mkdir()
        self.module = Module(
            format=1, id="library", title="Knihovna", requires=["school"], tables=[]
        )
        school = self.root / "modules/school"
        school.mkdir(parents=True)
        (school / "module.json").write_text(
            json.dumps({"permissions": {"school.view": "Číst"}})
        )

    def test_scoped_replies(self):
        self.assertEqual(fixtures(self.root, self.module, self.root)["get"], {})
        data = {
            "format": 1,
            "permissions": ["school.view"],
            "get": {"/api/v1/library/books": [[1], []]},
        }
        self.source.write_text(json.dumps(data))
        self.assertEqual(
            fixtures(self.root, self.module, self.root)["get"], data["get"]
        )

    def test_post_changes_only_a_declared_school_reply(self):
        key = "/api/v1/library/books"
        item = {"reply": {"id": 1}, "next": [{"id": 1}]}
        data = {"format": 1, "get": {key: [[]]}, "post": {key: [item]}}
        self.source.write_text(json.dumps(data))
        self.assertEqual(
            fixtures(self.root, self.module, self.root)["post"], data["post"]
        )
        for invalid in ({key: [item, item]}, {"/api/v1/auth/me": [item]}, {key: [{}]}):
            self.source.write_text(json.dumps({**data, "post": invalid}))
            with self.assertRaises(ValueError):
                fixtures(self.root, self.module, self.root)

    def test_reject_foreign_routes_and_unowned_rights(self):
        for config in (
            {"permissions": ["users.manage"]},
            {"get": {"/api/v1/auth/me": []}},
            {"get": {"/api/v1/library/items": {}}},
        ):
            self.source.write_text(json.dumps({"format": 1, "get": {}, **config}))
            with self.assertRaises(ValueError):
                fixtures(self.root, self.module, self.root)

    def test_select_host_contract_and_only_its_declared_assets(self):
        tools = self.root / "apps/web/node_modules/.bin"
        tools.mkdir(parents=True)
        for tool in ("vite", "tsc"):
            (tools / tool).touch()
        core = self.root / "packages/core-web"
        core.mkdir(parents=True)
        package = core / "package.json"
        package.write_text("{}")
        with self.assertRaisesRegex(ValueError, "preview-v1"):
            preview(self.root, self.module, self.root, 4175)

        (core / "chosen.tsx").touch()
        package.write_text(
            json.dumps(
                {
                    "exports": {"./preview-v1": "./chosen.tsx"},
                    "bodPreview": {"assets": ["custom"]},
                }
            )
        )
        assets = self.root / "apps/web/public/custom"
        assets.mkdir(parents=True)
        (assets / "mark.svg").write_text("<svg/>")
        (assets / "unrelated.txt").write_text("example")
        (self.root / "web/src").mkdir(parents=True)

        def inspect(command, *, cwd, env, check):
            self.assertEqual(env["BOD_ROOT"], str(self.root.resolve()))
            self.assertEqual((cwd / "public/custom/mark.svg").read_text(), "<svg/>")
            self.assertFalse((cwd / "public/custom/unrelated.txt").exists())
            self.assertTrue((cwd / "studio.tsx").exists())
            self.assertTrue(check)

        with patch("bodx.preview.subprocess.run", side_effect=inspect) as run:
            preview(self.root, self.module, self.root, 4175)
            run.assert_called_once()

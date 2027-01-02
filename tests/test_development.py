"""prace autora nad novou sablonou bez pristupu ke skole."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from bodx.wheel import validate_wheel


class Development(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        root = Path(work.name)
        self.folder = root / "library"
        self.target = root / "release.json"
        self.target.write_text('{"format":1,"core":{"version":"0.2.1"},"modules":{}}')
        license_file = root / "LICENSE"
        license_file.write_text("Test")
        self.cli(
            "init",
            "--title",
            "Knihovna",
            "--no-web",
            "--license-file",
            str(license_file),
        )

    def cli(self, command, *args, success=True, stdin=""):
        result = subprocess.run(
            [
                sys.executable,
                "-I",
                "-m",
                "bodx",
                command,
                self.folder,
                "--against",
                self.target,
                *args,
            ],
            input=stdin,
            capture_output=True,
            text=True,
            timeout=90,
            env={**os.environ, "BOD_TEST_SENTINEL": "fictional"},
        )
        self.assertEqual(result.returncode, 0 if success else 1, result.stderr)
        return result.stdout + result.stderr

    def test_pack_built_web_checks_both_versions(self):
        from bodx import Module
        from bodx.build import build_wheel

        source = self.folder
        manifest = source / "module.json"
        data = json.loads(manifest.read_text())
        data["web"] = {"enabled": True}
        manifest.write_text(json.dumps(data))
        self.folder = source.parent / "dist/library"
        web = self.folder / "web"
        web.mkdir(parents=True)
        (self.folder / "module.json").write_bytes(manifest.read_bytes())
        build_wheel(source, Module.model_validate(data), self.folder)
        release = self.folder.parent / "release.json"
        args = (
            "--publisher",
            "demo",
            "--license",
            "MIT",
            "--artifact",
            "demo.invalid/demo/library@sha256:" + "a" * 64,
            "--out",
            release,
            "--version",
        )

        def federation(version):
            (web / "mf-manifest.json").write_text(
                json.dumps(
                    {
                        "name": "library",
                        "metaData": {"buildInfo": {"buildVersion": version}},
                        "exposes": [
                            {"path": "./" + item}
                            for item in ("public", "definition", "plugin")
                        ],
                    }
                )
            )

        federation("0.1.1")
        self.cli("pack", *args, "0.1.1", success=False)
        self.cli("pack", *args, "0.1.0", success=False)
        self.assertFalse(release.exists())
        federation("0.1.0")
        self.cli("pack", *args, "0.1.0")
        self.assertEqual(json.loads(release.read_text())["manifest"], data)

    def test_release_contents_before_import(self):
        out = self.folder.parent / "release"
        self.cli("build", "--out", out)
        wheel = next(out.glob("*.whl"))
        manifest = json.loads((out / "module.json").read_bytes())
        validate_wheel(wheel, manifest, "0.1.0")
        with self.assertRaisesRegex(ValueError, "Manifest"):
            validate_wheel(wheel, {**manifest, "title": "Změna"}, "0.1.0")
        with self.assertRaises(ValueError):
            validate_wheel(wheel, manifest, "0.2.0")
        with ZipFile(wheel) as source:
            files = {path: source.read(path) for path in source.namelist()}
        for name, message in (
            ("bod_library/__init__.py", "RECORD"),
            ("bod_library/unlisted.txt", "RECORD"),
            ("other/data.txt", "Nepovolená"),
        ):
            with self.subTest(name=name):
                with ZipFile(wheel, "w") as archive:
                    for path, data in {**files, name: b"changed"}.items():
                        archive.writestr(path, data)
                with self.assertRaisesRegex(ValueError, message):
                    validate_wheel(wheel, manifest, "0.1.0")

    def test_metadata_does_not_import_plugin(self):
        (self.folder / "api/bod_library/__init__.py").write_text(
            "raise RuntimeError('broken')"
        )
        self.assertEqual(json.loads(self.cli("inspect"))["order"], ["library"])
        self.assertIn("broken", self.cli("test", "--local", success=False))
        (self.folder / "LICENSE").unlink()
        self.assertIn("LICENSE", self.cli("doctor", success=False))

    def test_debug_and_filter(self):
        output = self.cli(
            "test", "--local", "--debug", "--match", "*identity*", stdin="p name\nc\n"
        )
        self.assertIn("'library'", output)
        self.assertIn("test_identity", output)
        self.assertIn(
            "žádné testy",
            self.cli("test", "--local", "--match", "missing", success=False),
        )

    def test_failure_and_environment(self):
        path = self.folder / "tests/test_environment.py"
        path.write_text("""import os
import unittest

class Access(unittest.TestCase):
    def test_environment(self):
        self.assertNotIn("BOD_TEST_SENTINEL", os.environ)
""")
        self.cli("test", "--local")
        path.write_text(path.read_text() + '        self.fail("failed sample")\n')
        self.assertIn("failed sample", self.cli("test", "--local", success=False))

    def test_verify_uses_scenario_and_propagates_failure(self):
        test = self.folder / "tests/test_school.py"
        test.write_text("""import json
import os
import unittest
from pathlib import Path
from zipfile import ZipFile

from bodx.wheel import validate_wheel

class Schools(unittest.TestCase):
    def test_distinct_schools(self):
        schools=json.loads(Path(os.environ["BODX_SCENARIO"]).read_text())["schools"]
        first,second=schools
        self.assertNotEqual(first["id"],second["id"])
        self.assertEqual(first["users"][0]["id"],second["users"][0]["id"])
        self.assertNotEqual(first["lessons"],second["lessons"])
""")
        self.assertIn("test_distinct_schools", self.cli("verify", "--local"))
        test.write_text(test.read_text() + '        self.fail("verify failure")\n')
        self.assertIn("verify failure", self.cli("verify", "--local", success=False))

    def test_preview_requires_web(self):
        self.assertIn("webovou část", self.cli("dev", success=False))

    def test_seed_is_repeatable_and_never_replaces_files(self):
        def seed(path):
            return subprocess.run(
                [sys.executable, "-I", "-m", "bodx", "seed", "--out", path],
                capture_output=True,
                timeout=10,
            )

        first = self.folder / "one.json"
        second = self.folder / "two.json"
        self.assertEqual(seed(first).returncode, 0)
        self.assertEqual(seed(second).returncode, 0)
        self.assertEqual(first.read_bytes(), second.read_bytes())
        first.write_text("unchanged")
        self.assertEqual(seed(first).returncode, 1)
        self.assertEqual(first.read_text(), "unchanged")

    def test_isolated_default_refuses_remote_engine(self):
        from unittest.mock import patch

        with patch.dict(os.environ, {"DOCKER_HOST": "tcp://example.invalid:2376"}):
            self.assertIn("socket", self.cli("test", success=False))
            self.assertIn("socket", self.cli("verify", success=False))
            self.assertIn("--local", self.cli("test", "--debug", success=False))
        with patch.dict(os.environ, {"PATH": "", "DOCKER_HOST": ""}):
            self.assertIn("Docker", self.cli("test", success=False))

    def test_only_selected_sources_are_transmitted(self):
        from bodx.__main__ import from_folder
        from bodx.sandbox_input import sources

        module = from_folder(self.folder)
        (self.folder / "tests/.env").write_text("fictional")
        (self.folder / "tests/accounts.json").write_text("{}")
        data = sources(self.folder, module, "0.1.0")
        self.assertEqual(
            set(data),
            {
                "module.json",
                "api/pyproject.toml",
                "LICENSE",
                "api/bod_library/__init__.py",
                "tests/test_plugin.py",
            },
        )
        project = self.folder / "api/pyproject.toml"
        with project.open("a") as stream:
            stream.write('\n[tool.bodx]\ntest-data = ["layout.json"]\n')
        with self.assertRaises(ValueError):
            sources(self.folder, module, "0.1.0")
        (self.folder / "api/bod_library/layout.json").write_text("{}")
        (self.folder / "api/bod_library/private.json").write_text("{}")
        self.assertEqual(
            set(sources(self.folder, module, "0.1.0")) - set(data),
            {"api/bod_library/layout.json"},
        )
        link = self.folder / "tests/link.py"
        link.symlink_to(self.folder / "LICENSE")
        with self.assertRaises(ValueError):
            sources(self.folder, module, "0.1.0")
        link.unlink()
        link.hardlink_to(self.folder / "LICENSE")
        with self.assertRaises(ValueError):
            sources(self.folder, module, "0.1.0")

    @unittest.skipUnless(
        os.environ.get("BODX_TEST_DOCKER") == "1", "vyžaduje místní Docker"
    )
    def test_offline_build_and_databases(self):
        (self.folder / "tests/.env").write_text("fictional")
        test = self.folder / "tests/test_runtime.py"
        test.write_text("""import json
import os
import sqlite3
import unittest
from pathlib import Path
from zipfile import ZipFile

from bodx.wheel import validate_wheel

class Runtime(unittest.TestCase):
    def test_container(self):
        self.assertEqual(os.getuid(),65534)
        self.assertTrue(os.statvfs("/").f_flag & os.ST_RDONLY)
        self.assertFalse(Path("/var/run/docker.sock").exists())
        self.assertFalse(Path(__file__).with_name(".env").exists())
        self.assertNotIn("BOD_TEST_SENTINEL",os.environ)
        self.assertNotIn("DATABASE_URL",os.environ)
        self.assertEqual(len(Path("/proc/net/route").read_text().splitlines()),1)
        schools=json.loads(Path(os.environ["BODX_SCENARIO"]).read_text())["schools"]
        root=Path(os.environ["BODX_DATABASES"])
        for school in schools:
            db=sqlite3.connect(root / (school["id"]+".sqlite"))
            rows=db.execute("select record from users").fetchall()
            self.assertEqual([json.loads(r[0]) for r in rows],school["users"])
            db.execute("delete from users")
            db.commit()
            db.close()
""")
        self.cli("test")
        self.cli("verify")
        self.cli("test", "--match", "missing", success=False)
        test.write_text(test.read_text() + '        self.fail("fixture failure")\n')
        self.cli("test", success=False)

    @unittest.skipUnless(os.environ.get("BODX_TEST_DOCKER") == "1", "Docker")
    def test_isolated_job(self):
        from bodx import Release
        from bodx.sandbox import run_job

        manifest = self.folder / "module.json"
        data = json.loads(manifest.read_bytes())
        data["permissions"]["library.jobs.run"] = "Spustit místní úlohu"
        manifest.write_text(json.dumps(data))
        (self.folder / "api/bod_library/job_v1.py").write_text("""
import os
def run(request):
    print("never forward this log")
    if request.get("bad"):
        return ["invalid"]
    return dict(uid=os.getuid(),count=len(request["rows"]),
                secret=os.getenv("BOD_TEST_SENTINEL"))
""")
        out = self.folder.parent / "built"
        self.cli("build", "--out", out)
        (wheel,) = out.glob("*.whl")
        release = Release.model_validate(
            {
                "format": 1,
                "publisher": "demo",
                "version": wheel.name.split("-")[1],
                "license": "MIT",
                "core_version": "0.2.1",
                "artifact": "example.org/demo/library@sha256:" + "a" * 64,
                "manifest": data,
            }
        )
        from unittest.mock import patch

        self.enterContext(patch.dict(os.environ, BOD_TEST_SENTINEL="synthetic"))
        self.assertEqual(
            json.loads(run_job(release, wheel.read_bytes(), {"rows": [1, 2]})),
            {"uid": 65534, "count": 2, "secret": None},
        )
        with self.assertRaises(ValueError):
            run_job(release, wheel.read_bytes(), {"bad": True})
        release.manifest.permissions.clear()
        with self.assertRaises(ValueError):
            run_job(release, wheel.read_bytes(), {})

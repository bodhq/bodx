"""podpis vydani nesmi potvrdit jinou verzi nebo prepsat starsi vystup."""

import hashlib
import subprocess
import tempfile
import unittest
from pathlib import Path

from bodx.files import encode
from bodx.signing import sign


class Signing(unittest.TestCase):
    def test_exact_bytes(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            key = root / "test"
            subprocess.run(
                ["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key)],
                check=True,
            )
            manifest = root / "manifest.json"
            raw = encode(
                {
                    "schemaVersion": 2,
                    "mediaType": "application/vnd.oci.image.manifest.v1+json",
                    "annotations": {
                        "org.opencontainers.image.version": "1.0.0",
                        "org.opencontainers.image.licenses": "MIT",
                        "org.opencontainers.image.source": "https://example.org/demo/library",
                        "org.opencontainers.image.description": "Test",
                    },
                }
            )
            manifest.write_bytes(raw)
            release = root / "release.json"
            release.write_bytes(
                encode(
                    {
                        "format": 1,
                        "publisher": "demo",
                        "version": "1.0.0",
                        "license": "MIT",
                        "core_version": "0.2.1",
                        "artifact": "example.org/demo/library@sha256:"
                        + hashlib.sha256(raw).hexdigest(),
                        "manifest": {
                            "format": 1,
                            "id": "library",
                            "title": "Test",
                            "requires": [],
                            "tables": [],
                        },
                    }
                )
            )
            output = root / "release.sig"
            sign(release, manifest, key, output)
            self.assertTrue(output.is_file())
            with self.assertRaises(ValueError):
                sign(release, manifest, key, output)
            manifest.write_bytes(raw + b" ")
            with self.assertRaisesRegex(ValueError, "Otisk"):
                sign(release, manifest, key, root / "bad.sig")
            self.assertFalse((root / "bad.sig").exists())

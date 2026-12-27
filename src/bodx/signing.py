"""podpis hotoveho vydani bez spusteni kodu nebo stahovani balicku."""

import hashlib
import json
import subprocess
from pathlib import Path

from .files import MAX_CATALOG, encode, read, unique_keys, write
from .modules import Release


def sign(release: Path, manifest: Path, key: Path, destination: Path) -> None:
    data = read(release)
    metadata = Release.read(release)
    if encode(metadata.model_dump(exclude_unset=True)) != data:
        raise ValueError("Podepisovat lze jen přesný výstup příkazu pack.")
    raw = read(manifest, MAX_CATALOG)
    digest = hashlib.sha256(raw).hexdigest()
    if not metadata.artifact.endswith("@sha256:" + digest):
        raise ValueError("Otisk manifestu OCI neodpovídá vydání.")
    document = json.loads(raw, object_pairs_hook=unique_keys)
    annotations = document["annotations"]
    prefix = "org.opencontainers.image."
    if (
        document["schemaVersion"] != 2
        or document["mediaType"]
        not in {
            "application/vnd.oci.image.manifest.v1+json",
            "application/vnd.oci.image.index.v1+json",
        }
        or annotations[prefix + "version"] != metadata.version
        or annotations[prefix + "licenses"] != metadata.license
        or not annotations[prefix + "source"]
        or not annotations[prefix + "description"]
    ):
        raise ValueError("Anotace OCI neodpovídají vydání.")
    if destination.exists() or destination.is_symlink():
        raise ValueError("Pro podpis zvol nový soubor.")
    try:
        # soukromy klic neopousti OpenSSH, lze pouzit i verejny klic s agentem
        result = subprocess.run(
            [
                "ssh-keygen",
                "-q",
                "-Y",
                "sign",
                "-n",
                "bod-release-v1",
                "-f",
                str(key.resolve()),
            ],
            input=data,
            stdout=subprocess.PIPE,
            check=True,
            timeout=120,
        )
    except (OSError, subprocess.SubprocessError):
        raise ValueError("OpenSSH nedokončilo podpis vydání.") from None
    if not result.stdout.startswith(b"-----BEGIN SSH SIGNATURE-----"):
        raise ValueError("Chybí podpis OpenSSH.")
    write(destination, result.stdout)

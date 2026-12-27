"""spusteni s pevnym obrazem bez site, svazku a povereni skoly."""

import json
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from .files import MAX_DOCUMENT, encode, unique_keys
from .modules import Module, Release
from .sandbox_input import payload, wheel_payload

IMAGE = (
    "python:3.12-slim-bookworm@sha256:"
    "44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64"
)
TIMEOUT = 90

# samostatny casovy limit i pri preruseni spojeni s klientem dockeru
BOOTSTRAP = """
import io,os,subprocess,sys,zipfile
from pathlib import Path
os.chdir("/work")
status=dict(line.split(":",1) for line in open("/proc/self/status") if ":" in line)
active=any(int(path.read_text(),16)&1 for path in Path("/sys/class/net").glob("*/flags")
           if path.parent.name!="lo")
if (os.geteuid()!=65534 or int(status["CapEff"],16) or not int(status["NoNewPrivs"])
    or int(status["Seccomp"])!=2 or active
    or not os.statvfs("/").f_flag & os.ST_RDONLY):
    sys.exit(2)
with zipfile.ZipFile(io.BytesIO(sys.stdin.buffer.read())) as archive:
    archive.extractall()
command=("import sys;sys.path.insert(0,'/work/tools');"
         "from bodx.sandbox_worker import main;main()")
job=Path("request.json").is_file()
result=subprocess.run([sys.executable,"-I","-B","-c",command],timeout=75,
    env={"HOME":"/work","TMPDIR":"/work","PATH":"/usr/local/bin:/usr/bin:/bin"},
    stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
if result.returncode:
    sys.exit(1)
if job:
    import stat
    fd=os.open("response.json",os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    if not stat.S_ISREG(os.fstat(fd).st_mode):
        sys.exit(1)
    with os.fdopen(fd,"rb") as stream:
        sys.stdout.buffer.write(stream.read(MAX_RESPONSE))
""".replace("MAX_RESPONSE", str(MAX_DOCUMENT + 1))


def local_docker() -> list[str]:
    endpoint = os.environ.get("DOCKER_HOST")
    if not endpoint:
        try:
            endpoint = subprocess.check_output(
                [
                    "docker",
                    "context",
                    "inspect",
                    "--format",
                    "{{.Endpoints.docker.Host}}",
                ],
                timeout=10,
                text=True,
                stderr=subprocess.DEVNULL,
            ).strip()
        except (OSError, subprocess.SubprocessError):
            raise ValueError("Místní Docker není dostupný.") from None
    if not endpoint.startswith("unix:///") or not Path(endpoint[7:]).is_socket():
        raise ValueError("Vyžaduje se místní unixový socket Dockeru.")
    return ["docker", "--host", endpoint]


def check_runtime() -> list[str]:
    docker = local_docker()
    try:
        result = subprocess.run(
            [*docker, "image", "inspect", IMAGE],
            timeout=10,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except (OSError, subprocess.TimeoutExpired):
        raise ValueError("Docker neodpovídá.") from None
    if result.returncode:
        raise ValueError(
            f"Ověřte Docker a dostupnost obrazu pomocí docker pull {IMAGE}"
        )
    return docker


def command(cid: Path, docker: list[str]) -> list[str]:
    return [
        *docker,
        "run",
        "--rm",
        "--interactive",
        "--pull=never",
        "--cidfile",
        str(cid),
        "--network=none",
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--user=65534:65534",
        "--pids-limit=64",
        "--memory=384m",
        "--memory-swap=384m",
        "--cpus=1",
        "--ulimit=nofile=256:256",
        "--log-driver=none",
        "--tmpfs=/work:rw,nosuid,nodev,noexec,size=96m,mode=700,uid=65534,gid=65534",
        *[
            f"--env={key}="
            for proxy in (
                "http_proxy",
                "https_proxy",
                "ftp_proxy",
                "all_proxy",
                "no_proxy",
            )
            for key in (proxy, proxy.upper())
        ],
        IMAGE,
        "python",
        "-I",
        "-B",
        "-c",
        BOOTSTRAP,
    ]


def cleanup(cid: Path, docker: list[str]) -> None:
    if not cid.is_file():
        return
    identifier = cid.read_text().strip()
    if re.fullmatch("[a-f0-9]{64}", identifier):
        subprocess.run(
            [*docker, "rm", "-f", identifier],
            timeout=10,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )


def isolated(folder: Path, module: Module, version: str, match: str | None) -> None:
    docker = check_runtime()
    execute(docker, payload(folder, module, version, match))
    print("Izolované sestavení a testy skončily s návratovým kódem 0.")


def probe_release(release: Release, wheel: bytes) -> None:
    execute(check_runtime(), wheel_payload(release.manifest, release.version, wheel))


def run_job(release: Release, wheel: bytes, request: dict[str, object]) -> bytes:
    if f"{release.identifier}.jobs.run" not in release.manifest.permissions:
        raise ValueError("Modul nedeklaruje podporu úloh.")
    data = wheel_payload(release.manifest, release.version, wheel, encode(request))
    return execute(check_runtime(), data, collect=True)


def bounded_read(fd: int) -> bytes:
    with os.fdopen(fd, "rb") as stream:
        return stream.read(MAX_DOCUMENT + 1)


def execute(docker: list[str], data: bytes, *, collect: bool = False) -> bytes:
    with TemporaryDirectory(prefix="bodx-run-") as work:
        cid = Path(work) / "container"
        try:
            with ThreadPoolExecutor(max_workers=1) as pool:
                reader, writer = os.pipe()
                with os.fdopen(writer, "wb") as stream:
                    response = pool.submit(bounded_read, reader)
                    result = subprocess.run(
                        command(cid, docker),
                        input=data,
                        timeout=TIMEOUT,
                        stdout=stream if collect else subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                raw = response.result()
        except (KeyboardInterrupt, subprocess.TimeoutExpired):
            try:
                cleanup(cid, docker)
            except (OSError, subprocess.TimeoutExpired):
                raise ValueError("Nepodařilo se potvrdit úklid kontejneru.") from None
            raise ValueError("Izolovaný běh byl přerušen nebo překročil čas.") from None
        except FileNotFoundError:
            raise ValueError("Chybí Docker. Lokální kód nebyl spuštěn.") from None
        if result.returncode == 2:
            raise ValueError("Kontejner nesplňuje požadavky izolace.")
        if result.returncode in (125, 126, 127):
            raise ValueError(
                f"Ověřte Docker a dostupnost obrazu pomocí docker pull {IMAGE}"
            )
        if result.returncode:
            raise ValueError("Izolované sestavení, registrace nebo testy selhaly.")
        if not collect:
            return b""
        try:
            if len(raw) > MAX_DOCUMENT:
                raise ValueError
            value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_keys)
            if not isinstance(value, dict):
                raise ValueError
            return encode(value)
        except (ValueError, RecursionError, OverflowError):
            raise ValueError("Neplatná odpověď izolované úlohy.") from None

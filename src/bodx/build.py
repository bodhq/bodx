"""mistni sestaveni duveryhodneho modulu mimo zdrojovy strom bodu"""

import errno
import os
import shutil
import subprocess
import tomllib
from pathlib import Path
from tempfile import TemporaryDirectory

from pydantic import TypeAdapter

from .files import encode, load, read, write
from .modules import Module, Target, Version
from .wheel import validate_wheel

WEB_ENTRIES = ("entry.tsx", "module.ts", "public.ts", "styles.css", "i18n/index.ts")


def check_project(folder: Path, module: Module, target: Target) -> str | None:
    api = folder / "api"
    web = folder / "web"
    # samotny manifest zustava platnym vstupem pro kontrolu metadat
    if not api.exists() and not web.exists():
        return None

    project = tomllib.loads(read(api / "pyproject.toml").decode())["project"]
    namespace = f"bod_{module.id}"
    if (
        project["name"] != f"bod-{module.id}"
        or project["entry-points"]["bod.modules"].get(module.id)
        != f"{namespace}:plugin"
        or not (api / namespace / "__init__.py").is_file()
    ):
        raise ValueError("Registrace balíčku neodpovídá identitě modulu.")
    version = TypeAdapter(Version).validate_python(project["version"], strict=True)
    if f"bod-core=={target.version}" not in project["dependencies"]:
        raise ValueError("Balíček musí uvádět přesnou verzi cílového jádra bod-core.")
    if module.web.enabled != web.is_dir():
        raise ValueError("Adresář web neodpovídá hodnotě web.enabled.")
    if module.web.enabled:
        package = load(web / "package.json")
        if (
            package["name"] != f"@bod/{module.id}"
            or package["version"] != version
            or package["exports"]["."] != "./src/public.ts"
        ):
            raise ValueError(
                "Název, verze nebo veřejný vstup webu nesouhlasí s modulem."
            )
        peer = package.get("peerDependencies", {}).get("@bod/core")
        if peer != target.version:
            raise ValueError("Web modulu vyžaduje jinou verzi jádra.")
        for path in WEB_ENTRIES:
            if not (web / "src" / path).is_file():
                raise ValueError(f"Chybí web/src/{path}.")
    return version


def missing_web_tools(root: Path) -> list[str]:
    tools = root / "apps/web/node_modules/.bin"
    return [name for name in ("vite", "tsc") if not (tools / name).is_file()]


def build_web(root: Path, source: Path, stage: Path, module: Module, out: Path) -> None:
    # konfiguraci vite prebirame z vybrane verze bodu bez uprav jeho workspace
    host = root / "apps/web"
    core = root / "packages/core-web"
    tools = host / "node_modules/.bin"
    if missing_web_tools(root):
        raise ValueError("Pro web použijte připravenou pracovní kopii bodu.")
    app = stage / "apps/web"
    shutil.copytree(host / "config", app / "config")
    for name in ("vite.config.ts", "package.json"):
        shutil.copyfile(host / name, app / name)
    (app / "node_modules").symlink_to(host / "node_modules", target_is_directory=True)
    web = stage / "modules" / module.id / "web"
    shutil.copytree(source / "web/src", web / "src")
    shutil.copyfile(source / "web/package.json", web / "package.json")
    shutil.copyfile(source / "module.json", web.parent / "module.json")
    shutil.copyfile(source / "LICENSE", stage / "LICENSE")
    dependencies = web / "node_modules"
    (dependencies / "@bod").mkdir(parents=True)
    (dependencies / "@bod/core").symlink_to(core, target_is_directory=True)
    for name in ("react", "react-dom", "lucide-react", "@types"):
        (dependencies / name).symlink_to(
            core / "node_modules" / name, target_is_directory=True
        )

    write(
        web / "tsconfig.json",
        encode(
            {
                "extends": str(root / "tsconfig.base.json"),
                "compilerOptions": {
                    "jsx": "react-jsx",
                    "lib": ["dom", "dom.iterable", "esnext"],
                    "noEmit": True,
                    "types": ["vite/client"],
                },
                "include": ["src"],
            }
        ),
    )
    (dependencies / "vite").symlink_to(
        host / "node_modules/vite", target_is_directory=True
    )
    subprocess.run([tools / "tsc", "--project", web], cwd=app, check=True)
    subprocess.run(
        [tools / "vite", "build", "--outDir", out / "web"],
        env=dict(os.environ, BOD_MODULE=module.id, BOD_CACHE_DIR=str(stage / "cache")),
        cwd=app,
        check=True,
    )
    check_web_output(out, module, load(web / "package.json")["version"])


def check_web_output(out: Path, module: Module, version: str) -> None:
    manifest = load(out / "web/mf-manifest.json")
    entries = {item["path"] for item in manifest["exposes"]}
    if (
        manifest["name"] != module.id
        or manifest["metaData"]["buildInfo"]["buildVersion"] != version
        or not {"./plugin", "./definition", "./public"} <= entries
    ):
        raise ValueError("Federovaný manifest neodpovídá modulu.")


def check_pack(folder: Path, module: Module, target: Target, version: str) -> None:
    wheels = list(folder.glob("*.whl"))
    if (folder / "api").exists() or not wheels:
        source_version = check_project(folder, module, target)
        if source_version is not None and version != source_version:
            raise ValueError("Verze vydání neodpovídá zdrojům.")
        return
    if len(wheels) != 1 or wheels[0].is_symlink():
        raise ValueError("Chybí jednoznačný balíček pro Python.")
    validate_wheel(wheels[0], module.document(), version)
    if module.web.enabled != (folder / "web").is_dir():
        raise ValueError("Adresář web neodpovídá hodnotě web.enabled.")
    if module.web.enabled:
        check_web_output(folder, module, version)


def build(folder: Path, module: Module, source: Path, destination: Path) -> None:
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(errno.EEXIST, "Cíl už existuje", str(destination))
    license_text = read(folder / "LICENSE")
    if not license_text.decode("utf-8").strip():
        raise ValueError("Před sestavením doplňte licenci modulu.")
    with TemporaryDirectory(prefix="bodx-") as directory:
        stage = Path(directory)
        out = stage / "output"
        write(out / "module.json", encode(module.document()))
        write(out / "LICENSE", license_text)
        if module.web.enabled:
            build_web(source.resolve(), folder, stage, module, out)
        build_wheel(folder, module, out)
        shutil.copytree(out, destination, ignore=shutil.ignore_patterns(".gitignore"))


def build_wheel(
    folder: Path, module: Module, out: Path, *, env: dict[str, str] | None = None
) -> Path:
    subprocess.run(
        ["uv", "build", "--wheel", "--out-dir", out, folder / "api"],
        check=True,
        env=env,
    )
    wheels = list(out.glob("*.whl"))
    if len(wheels) != 1:
        raise ValueError("Chybí jednoznačný balíček pro Python.")
    version = tomllib.loads(read(folder / "api/pyproject.toml").decode())["project"][
        "version"
    ]
    validate_wheel(wheels[0], module.document(), version)
    return wheels[0]

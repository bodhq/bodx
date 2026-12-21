"""vydani modulu a kontrola proti cilove sestave bodu"""

from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any, Literal

from bod_module_kit import discover, resolve, validate
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, field_validator

from .files import MAX_CATALOG, load

Version = Annotated[
    str,
    Field(
        pattern=r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$", max_length=40
    ),
]
Label = Annotated[
    str, Field(min_length=1, max_length=160, pattern=r"^[^\p{C}\s][^\p{C}]*$")
]
Manifest = dict[str, Any]


class Metadata(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Web(Metadata):
    enabled: bool = True


class Api(Metadata):
    hooks: dict[Label, Label] = Field(default_factory=dict)
    role_scope: Label | None = None


class Role(Metadata):
    title: Label
    permissions: list[Label]
    context: Label | None = None


class Versioned(Metadata):
    format: Literal[1]

    @field_validator("format", mode="before")
    @classmethod
    def numeric_format(cls, value: object) -> object:
        if type(value) is not int:
            raise ValueError("Chybí číselná verze formátu.")
        return value


class Module(Versioned):
    # na vstupu omezime tvar dokumentu, vlastnictvi a zavislosti resi bod_module_kit
    id: Label
    title: Label
    requires: list[Label]
    tables: list[Label]
    routers: list[Label] = Field(default_factory=list)
    permissions: dict[Label, Label] = Field(default_factory=dict)
    roles: dict[Label, Role] = Field(default_factory=dict)
    role_contexts: dict[Label, Label] = Field(default_factory=dict)
    api: Api = Field(default_factory=Api)
    web: Web = Field(default_factory=Web)

    @field_validator("requires", "routers", "tables")
    @classmethod
    def unique(cls, value: list[str]) -> list[str]:
        if len(set(value)) != len(value):
            raise ValueError("Opakovaná položka v seznamu modulu.")
        return value

    def document(self) -> Manifest:
        return self.model_dump(exclude_unset=True)


class Release(Versioned):
    # manifest se predava beze zmeny, metadata vydani se k nemu pouze pripoji
    publisher: str = Field(pattern=r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$", max_length=100)
    version: Version
    core_version: Version
    artifact: str = Field(
        pattern=r"^[a-z0-9][a-z0-9.:-]*(/[a-z0-9][a-z0-9._-]*)+@sha256:[0-9a-f]{64}$",
        max_length=512,
    )
    license: Label
    manifest: Module

    @property
    def identifier(self) -> str:
        return self.manifest.id

    @property
    def key(self) -> tuple[str, str]:
        return self.identifier, self.version

    @classmethod
    def read(cls, path: Path) -> "Release":
        return cls.model_validate(load(path))


@dataclass(frozen=True)
class Target:
    version: str
    modules: dict[str, Manifest]

    @classmethod
    def read(cls, source: Path) -> "Target":
        # prijmeme duveryhodny zdrojovy strom nebo hotovy katalog instalatoru
        if source.is_dir():
            version = load(source / "apps/web/package.json").get("version")
            modules = discover(source / "modules")
            if not modules:
                raise ValueError("Zdrojový strom neobsahuje manifesty modulů.")
        else:
            catalog = load(source, MAX_CATALOG)
            if type(catalog.get("format")) is not int or catalog["format"] != 1:
                raise ValueError("Neznámý formát release.json.")
            version = catalog["core"]["version"]
            modules = catalog["modules"]
            if not isinstance(modules, dict):
                raise ValueError("Chybí seznam modulů vydání.")
            validate(modules)
        return cls(TypeAdapter(Version).validate_python(version, strict=True), modules)

    def check(self, manifests: list[Module]) -> list[str]:
        catalog = self.modules.copy()
        requested = []
        for manifest in manifests:
            identifier = manifest.id
            if identifier in catalog:
                raise ValueError(f"Identifikátor {identifier} už patří jinému modulu.")
            catalog[identifier] = manifest.document()
            requested.append(identifier)
        validate(catalog)
        return resolve(requested, catalog)

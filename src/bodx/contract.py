"""spolecna pravidla pro sestaveni profilu a jeho zarazeni do indexu"""

import json
from hashlib import sha256
from pathlib import Path
from typing import Annotated, Any, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

TARGET = Path(__file__).with_name("target.json")
VERSION = r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$"
SLUG = r"[a-z][a-z0-9]*(-[a-z0-9]+)*"
Version = Annotated[str, Field(pattern=VERSION, max_length=40)]
Label = Annotated[str, Field(min_length=1, max_length=100, pattern=r"^[^\p{C}]+$")]


def unique_keys(items: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in items:
        if key in result:
            raise ValueError("JSON obsahuje opakovaný klíč.")
        result[key] = value
    return result


def encode(value: object) -> bytes:
    text = json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2)
    return (text + "\n").encode()


class Profile(BaseModel):
    # verze obalky, vydani balicku a revize mapovani jsou nezavisle
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)

    format: Literal[1]
    id: str = Field(pattern=f"^{SLUG}/{SLUG}$", max_length=100)
    version: Version
    revision: int = Field(ge=1)
    source_version: Label
    target: Label
    target_revision: int = Field(ge=1)
    contract_version: int = Field(ge=1)
    core_version: Version
    dependencies: list[Label]
    permissions: list[Label]
    columns: dict[str, Label]

    @model_validator(mode="after")
    def unique_columns(self) -> Self:
        if len(set(self.columns.values())) != len(self.columns):
            raise ValueError("Každé pole potřebuje vlastní sloupec.")
        return self

    @property
    def filename(self) -> str:
        return f"{self.id.replace('/', '_')}_{self.version}.zip"


class Contract:
    def __init__(self) -> None:
        data = TARGET.read_bytes()
        rules = json.loads(data.decode("utf-8"), object_pairs_hook=unique_keys)
        if type(rules["format"]) is not int or rules["format"] != 1:
            raise ValueError("Neznámý formát pravidel importu osob.")
        self.digest = sha256(data).hexdigest()
        self.target: dict[str, Any] = rules["target"]
        self.fields: dict[str, dict[str, Any]] = rules["fields"]
        self.columns: list[str] = self.target["columns"]
        self.version: int = rules["contract_version"]
        self.core: str = rules["core_version"]
        self.delimiter = {"comma": ",", "semicolon": ";", "tab": "\t"}[
            rules["delimiter"]
        ]

    def schema(self) -> dict[str, Any]:
        schema = Profile.model_json_schema()
        fields = schema["properties"]
        fields["contract_version"]["const"] = self.version
        fields["core_version"]["const"] = self.core
        fields["target"]["const"] = self.target["id"]
        fields["target_revision"]["const"] = self.target["revision"]
        for key in ("permissions", "dependencies"):
            values = self.target[key]
            fields[key].update(
                items={"enum": values},
                uniqueItems=True,
                minItems=len(values),
                maxItems=len(values),
            )
        column = fields["columns"]["additionalProperties"]
        fields["columns"].update(
            properties=dict.fromkeys(self.columns, column),
            required=self.columns,
            additionalProperties=False,
        )
        return schema

    def template(self, identifier: str) -> Profile:
        return Profile(
            format=1,
            id=identifier,
            version="0.1.0",
            revision=1,
            source_version="demo-1",
            target=self.target["id"],
            target_revision=self.target["revision"],
            contract_version=self.version,
            core_version=self.core,
            dependencies=self.target["dependencies"],
            permissions=self.target["permissions"],
            columns={key: key for key in self.columns},
        )

    def validate(self, data: bytes) -> Profile:
        raw = json.loads(data.decode("utf-8"), object_pairs_hook=unique_keys)
        if not isinstance(raw, dict) or type(raw.get("format")) is not int:
            raise ValueError("Chybí číselná verze formátu profilu.")
        profile = Profile.model_validate(raw)
        if (profile.target, profile.target_revision) != (
            self.target["id"],
            self.target["revision"],
        ):
            raise ValueError("Nepodporovaný cílový profil nebo jeho revize.")
        if (
            profile.contract_version != self.version
            or profile.core_version != self.core
        ):
            raise ValueError("Nesouhlasí verze kontraktu nebo jádra.")
        if sorted(profile.dependencies) != sorted(self.target["dependencies"]):
            raise ValueError("Závislosti neodpovídají cílovému profilu.")
        if sorted(profile.permissions) != sorted(self.target["permissions"]):
            raise ValueError("Oprávnění neodpovídají cílovému profilu.")
        if set(profile.columns) != set(self.columns):
            raise ValueError("Mapování neodpovídá polím cílového profilu.")
        return profile

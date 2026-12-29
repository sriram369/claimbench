"""Load and validate portable scenario documents."""

from __future__ import annotations

import json
from collections.abc import Mapping
from functools import cache
from importlib.resources import files
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from .models import ValidatedScenario


class ScenarioValidationError(ValueError):
    """A portable scenario failed schema validation."""


@cache
def _validator() -> Draft202012Validator:
    resource = files("claimbench").joinpath("data/scenario-v1.schema.json")
    if resource.is_file():
        schema_text = resource.read_text(encoding="utf-8")
    else:
        source_schema = Path(__file__).parents[3] / "schemas/scenario/v1/scenario.schema.json"
        schema_text = source_schema.read_text(encoding="utf-8")
    schema = json.loads(schema_text)
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def validate_scenario(document: Mapping[str, Any]) -> ValidatedScenario:
    """Validate a mapping and return an immutable boundary wrapper."""

    errors = sorted(_validator().iter_errors(document), key=lambda item: list(item.absolute_path))
    if errors:
        error = errors[0]
        location = "/" + "/".join(str(part) for part in error.absolute_path)
        raise ScenarioValidationError(f"{location or '/'}: {error.message}") from error
    return ValidatedScenario(document)


def load_scenario(path: str | Path) -> ValidatedScenario:
    """Load a UTF-8 JSON scenario and validate it against the packaged schema."""

    source = Path(path)
    try:
        document = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ScenarioValidationError(f"cannot load scenario {source}: {error}") from error
    if not isinstance(document, Mapping):
        raise ScenarioValidationError("/: scenario document must be a JSON object")
    return validate_scenario(document)

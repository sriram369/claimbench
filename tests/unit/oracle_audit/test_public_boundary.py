from __future__ import annotations

import ast
from pathlib import Path


def test_oracle_audit_imports_only_public_package_boundaries() -> None:
    package = Path("src/claimbench/oracle_audit")
    forbidden = (
        "claimbench.api.evaluation",
        "claimbench.api.models",
        "claimbench.core.models",
        "claimbench.evaluation.evaluator",
        "claimbench.evaluation.models",
        "claimbench.environments",
    )
    imports = []
    for path in sorted(package.glob("*.py")):
        tree = ast.parse(path.read_text(), filename=str(path))
        imports.extend(
            node.module
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom) and node.module is not None
        )
        imports.extend(
            alias.name
            for node in ast.walk(tree)
            if isinstance(node, ast.Import)
            for alias in node.names
        )

    assert not any(name.startswith(forbidden) for name in imports)

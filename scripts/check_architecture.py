"""Check feature/shared dependency direction, public imports and API boundaries."""

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
errors = []
src = ROOT / "frontend/src"
for path in src.rglob("*"):
    if path.suffix not in {".vue", ".ts"}:
        continue
    relative = path.relative_to(src)
    source = path.read_text()
    for specifier in re.findall(r"(?:from\s*|import\s*\(|import\s*)[\'\"]([^\'\"]+)[\'\"]", source):
        if specifier.startswith("@/"):
            target = src / specifier[2:]
        elif specifier.startswith("."):
            target = (path.parent / specifier).resolve()
        else:
            continue
        try:
            parts = target.relative_to(src).parts
        except ValueError:
            continue
        if relative.parts[0] == "shared" and parts[0] in {"app", "features"}:
            errors.append(f"{relative}: shared imports {specifier}")
        if relative.parts[0] == "features" and parts[0] == "app":
            errors.append(f"{relative}: feature imports app composition {specifier}")
        if (
            relative.parts[0] == "features"
            and parts[0] == "features"
            and relative.parts[1] != parts[1]
        ):
            if len(parts) > 2 and parts[2] != "index":
                errors.append(
                    f"{relative}: cross-feature import must use public index: {specifier}"
                )
for path in (ROOT / "daymark/api/v1").glob("*.py"):
    tree = ast.parse(path.read_text())
    services = {
        alias.asname or alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and (node.module or "").startswith("daymark.")
        for alias in node.names
    }
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr in {"insert", "submit", "cancel", "db_set", "set_value", "sql"}
            and not (isinstance(node.func.value, ast.Name) and node.func.value.id in services)
        ):
            errors.append(
                f"{path.relative_to(ROOT)}:{node.lineno}: document writes belong in a use-case service"
            )
if errors:
    raise SystemExit("\n".join(errors))
print(
    "Architecture boundaries passed: shared/feature direction, public feature imports, API write separation."
)

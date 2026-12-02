import json
import tomllib

from fastapi import APIRouter, Depends, HTTPException
from packaging.requirements import InvalidRequirement, Requirement
from pydantic import BaseModel, Field

from app.core.dependencies import get_current_user
from app.models.user import User
from app.services.intelligence import redact_secrets

router = APIRouter(prefix="", tags=["Environment"])


def parse_requirement(value: str, section: str) -> dict[str, str] | None:
    try:
        requirement = Requirement(value)
    except InvalidRequirement:
        return None
    version = str(requirement.specifier) or ("direct reference" if requirement.url else "unconstrained")
    return {"name": requirement.name, "version": version, "section": section}


class ManifestInput(BaseModel):
    language: str
    content: str = Field(min_length=1, max_length=2_000_000)
    manifest_name: str = "manifest"


@router.post("/environment/analyze")
async def analyze_environment(
    manifest: ManifestInput,
    _: User = Depends(get_current_user),
) -> dict:
    name = manifest.manifest_name.lower()
    dependencies = []
    issues = []

    safe_content = redact_secrets(manifest.content)
    try:
        if name.endswith(".txt"):
            for line in safe_content.splitlines():
                line = line.strip()
                if line and not line.startswith(("#", "-")):
                    requirement = parse_requirement(line, "requirements.txt")
                    if requirement:
                        dependencies.append(requirement)
                    else:
                        issues.append("A requirements.txt line could not be parsed.")
        elif name.endswith(".json") or manifest.language.lower() in {"javascript", "typescript", "node.js"}:
            data = json.loads(safe_content)
            if "packages" in data and isinstance(data["packages"], dict):
                for package_path, package_data in data["packages"].items():
                    if not package_path or not package_path.startswith("node_modules/"):
                        continue
                    dependencies.append({
                        "name": package_path.removeprefix("node_modules/"),
                        "version": str(package_data.get("version", "unknown")),
                        "section": "package-lock",
                    })
            else:
                for section in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
                    for package, version in (data.get(section) or {}).items():
                        dependencies.append({"name": package, "version": str(version), "section": section})
        elif name.endswith(".toml") or manifest.language.lower() == "python":
            data = tomllib.loads(safe_content)
            project = data.get("project", {})
            for requirement in project.get("dependencies", []):
                parsed = parse_requirement(requirement, "dependencies")
                if parsed:
                    dependencies.append(parsed)
            for group, requirements in (project.get("optional-dependencies") or {}).items():
                for requirement in requirements:
                    parsed = parse_requirement(requirement, group)
                    if parsed:
                        dependencies.append(parsed)
            poetry = data.get("tool", {}).get("poetry", {}).get("dependencies", {})
            for package, version in poetry.items():
                if package.lower() != "python":
                    dependencies.append({"name": package, "version": str(version), "section": "poetry"})
    except (json.JSONDecodeError, tomllib.TOMLDecodeError) as exc:
        raise HTTPException(status_code=422, detail=f"Invalid dependency manifest: {exc}") from exc

    if not dependencies:
        issues.append("No dependencies were recognized in the supplied manifest.")
    return {
        "language": manifest.language,
        "manifest_name": manifest.manifest_name,
        "dependencies": dependencies,
        "confirmed_conflicts": [],
        "warnings": issues,
    }


@router.post("/environment/compare")
def compare_environment(payload: dict, _: User = Depends(get_current_user)) -> dict:
    left = payload.get("left") or {}
    right = payload.get("right") or {}
    differences = [
        {"key": key, "left": left.get(key), "right": right.get(key)}
        for key in sorted(set(left) | set(right))
        if left.get(key) != right.get(key)
    ]
    return {"differences": differences, "match": not differences}

#!/usr/bin/env python3
"""Zero-dependency cross-agent validator for cli-forge-skills (agentskills.io)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ALLOWED_FRONTMATTER_KEYS = {
    "name",
    "description",
    "license",
    "compatibility",
    "metadata",
    "allowed-tools",
}
NAME_REGEX = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
LINK_REGEX = re.compile(r"\[[^\]]+\]\((\./[^)#]+)\)")
SECRET_PATTERNS = [
    (re.compile(r"sk-[A-Za-z0-9]{20,}"), "OpenAI/OpenRouter-style API key"),
    (re.compile(r"ghp_[A-Za-z0-9]{30,}"), "GitHub Personal Access Token"),
    (re.compile(r"AIza[0-9A-Za-z\-_]{35}"), "Google API key"),
    (re.compile(r"AKIA[0-9A-Z]{16}"), "AWS Access Key ID"),
]


def parse_frontmatter(text: str) -> tuple[dict[str, str], list[str], str]:
    errors: list[str] = []
    if not text.startswith("---\n") and not text.startswith("---\r\n"):
        return {}, ["SKILL.md must start at line 1 with '---' YAML frontmatter."], text

    lines = text.splitlines()
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return {}, ["YAML frontmatter is not closed with '---'."], text

    fields: dict[str, str] = {}
    current_key: str | None = None
    for line in lines[1:end_idx]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.startswith(" ") or line.startswith("\t"):
            if current_key:
                fields[current_key] = (fields[current_key] + " " + line.strip()).strip()
            continue
        if ":" not in line:
            errors.append(f"Malformed frontmatter line: {line}")
            continue
        key, val = line.split(":", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        fields[key] = val
        current_key = key

    body = "\n".join(lines[end_idx + 1 :])
    return fields, errors, body


def validate_skill_dir(skill_dir: Path, max_lines: int = 500) -> list[str]:
    errors: list[str] = []
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.exists():
        return [f"{skill_dir}: missing required SKILL.md"]

    raw = skill_md.read_text(encoding="utf-8")
    total_lines = len(raw.splitlines())
    if total_lines > max_lines:
        errors.append(f"{skill_md}: {total_lines} lines exceeds max {max_lines} lines.")

    fields, fm_errors, body = parse_frontmatter(raw)
    errors.extend(f"{skill_md}: {e}" for e in fm_errors)

    unknown = set(fields.keys()) - ALLOWED_FRONTMATTER_KEYS
    if unknown:
        errors.append(f"{skill_md}: non-portable frontmatter keys {sorted(unknown)}")

    name = fields.get("name", "")
    if not name:
        errors.append(f"{skill_md}: missing required 'name' field.")
    else:
        if len(name) > 64 or not NAME_REGEX.match(name):
            errors.append(
                f"{skill_md}: invalid name '{name}' (must be lowercase alphanumeric + hyphens, <=64 chars)."
            )
        if name != skill_dir.name:
            errors.append(
                f"{skill_md}: frontmatter name '{name}' does not match folder '{skill_dir.name}'."
            )

    desc = fields.get("description", "")
    if not desc:
        errors.append(f"{skill_md}: missing required 'description' field.")
    elif len(desc) > 1024:
        errors.append(f"{skill_md}: description length {len(desc)} exceeds 1024 chars.")

    if not body.strip():
        errors.append(f"{skill_md}: instruction body is empty.")

    for rel_link in LINK_REGEX.findall(body):
        target = (skill_dir / rel_link).resolve()
        if not target.exists():
            errors.append(f"{skill_md}: broken relative link '{rel_link}'.")

    for file_path in skill_dir.rglob("*"):
        if file_path.is_file() and file_path.suffix in {".md", ".py", ".json", ".yml", ".yaml", ".txt", ".js"}:
            content = file_path.read_text(encoding="utf-8", errors="ignore")
            for pattern, label in SECRET_PATTERNS:
                if pattern.search(content):
                    errors.append(f"{file_path}: potential hardcoded secret detected ({label}).")
            if file_path.suffix == ".json":
                try:
                    json.loads(content)
                except json.JSONDecodeError as exc:
                    errors.append(f"{file_path}: invalid JSON ({exc}).")

    return errors


def validate_repo_json(repo_root: Path) -> list[str]:
    errors: list[str] = []
    json_targets: list[Path] = []
    manifest = repo_root / "manifest.json"
    if manifest.exists():
        json_targets.append(manifest)
    schemas_dir = repo_root / "schemas"
    if schemas_dir.is_dir():
        json_targets.extend(sorted(schemas_dir.glob("*.json")))

    for path in json_targets:
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"{path}: invalid JSON ({exc}).")
    return errors


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(
        description="Validate all skills in ./skills and root JSON schemas against portable agentskills.io rules."
    )
    parser.add_argument("--skills-dir", type=Path, default=Path("skills"), help="Path to skills directory.")
    parser.add_argument("--max-lines", type=int, default=500, help="Max allowed lines in SKILL.md.")
    args = parser.parse_args()

    repo_root = args.skills_dir.resolve().parent
    all_errors: list[str] = validate_repo_json(repo_root)

    if not args.skills_dir.exists():
        print(f"ERROR: skills directory not found: {args.skills_dir}", file=sys.stderr)
        return 2

    skill_dirs = sorted(p for p in args.skills_dir.iterdir() if p.is_dir() and not p.name.startswith("."))
    if not skill_dirs:
        print("ERROR: no skill directories found.", file=sys.stderr)
        return 2

    for sdir in skill_dirs:
        all_errors.extend(validate_skill_dir(sdir, max_lines=args.max_lines))

    if all_errors:
        print(f"FAILED: {len(all_errors)} validation issue(s) across {len(skill_dirs)} skill(s):", file=sys.stderr)
        for err in all_errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(f"PASSED: validated {len(skill_dirs)} skill(s) and repository schemas cleanly.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

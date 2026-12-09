"""After a merge, rewrite item IDs in fabric/ using GitHub variables listed in bindings.yml."""
import json
import os
import sys
from pathlib import Path

import yaml

BRANCH_TO_ENV = {"test": "TEST", "main": "PROD"}
SOURCE_ENVS = {"TEST": ["DEV"], "PROD": ["DEV", "TEST"]}  # IDs that may arrive on that branch


def load_items() -> list[str]:
    """Logical names to bind, e.g. ['WS_ID', 'LH_NEW_ID']."""
    data = yaml.safe_load(Path(".github/bindings.yml").read_text(encoding="utf-8"))
    return data["items"]


def get_var(gh_vars: dict, key: str) -> str:
    """Read one GitHub variable; stop with a clear error if it is missing."""
    if key not in gh_vars:
        raise SystemExit(f"Missing GitHub variable: {key}")
    return gh_vars[key]


def load_pairs(env: str) -> list[tuple[str, str]]:
    """(old_id, new_id) pairs: each source-env value mapped to the target-env value."""
    gh_vars = json.loads(os.environ["GH_VARS"])
    return [
        (get_var(gh_vars, f"{src}_{name}"), get_var(gh_vars, f"{env}_{name}"))
        for name in load_items()
        for src in SOURCE_ENVS[env]
    ]


def rewrite_file(path: Path, pairs: list[tuple[str, str]]) -> bool:
    """Apply replacements to one file. True if it changed."""
    try:
        original = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return False  # binary, skip
    updated = original
    for old_id, new_id in pairs:
        updated = updated.replace(old_id, new_id)
    if updated == original:
        return False
    path.write_text(updated, encoding="utf-8")
    return True


def main(branch: str) -> None:
    env = BRANCH_TO_ENV[branch]
    pairs = load_pairs(env)
    changed = [p for p in Path("fabric").rglob("*") if p.is_file() and rewrite_file(p, pairs)]
    print(f"{len(changed)} file(s) bound to {env}")
    for p in changed:
        print("  -", p)


if __name__ == "__main__":
    main(sys.argv[1])

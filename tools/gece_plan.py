"""Read the fixed memory pilot or the full alpha task graph."""
import hashlib
import json
from pathlib import Path
import re


def read_queue(root, alpha):
    root = Path(root)
    base = "gece/plan.json"
    plan = json.loads((root / base).read_bytes())
    inputs = [base]
    if alpha:
        spec = "gece/alfa.json"
        config = json.loads((root / spec).read_bytes())
        if (config["start"], config["end"], config["release"]) != (plan["start"], plan["end"], "qemu-product"):
            raise ValueError("Invalid alpha schedule or release test")
        inputs.append(spec)
        for name in config["tracks"]:
            if not re.fullmatch(r"gece/tracks/[a-z]+\.json", name) or name in inputs:
                raise ValueError("Invalid task track")
            plan["tasks"].extend(json.loads((root / name).read_bytes()))
            inputs.append(name)
        plan["tasks"].sort(key=lambda t: t["week"])
    return plan, inputs


def load_plan(root, alpha=False):
    plan, inputs = read_queue(root, alpha)
    digest = hashlib.sha256()
    owners, ids = {}, set()
    for name in inputs:
        digest.update((root / name).read_bytes())
    for task in plan["tasks"]:
        name = task["id"]
        if name in ids or not re.fullmatch(r"[a-z0-9][a-z0-9-]+", name):
            raise ValueError("Invalid or duplicate task id")
        ids.add(name)
        safe = r"(?:boot|crates)/(?:[A-Za-z0-9_]+/)*[A-Za-z0-9_]+\.rs"
        if (not task["files"] or not all(re.fullmatch(safe, p) for p in task["files"])
                or any(p in owners for p in task["files"])
                or any(p not in owners for p in task["context"])
                or not re.fullmatch(r"gece/kabul/[a-z0-9_]+\.rs", task["probe"])
                or task.get("guest_variant") not in (None, "svc")
                or ("guest_variant" in task and not task.get("guest"))):
            raise ValueError(f"Invalid ownership, dependencies or acceptance probe for {name}")
        digest.update((root / task["probe"]).read_bytes())
        owners.update(dict.fromkeys(task["files"], name))
    return plan, digest.hexdigest(), owners, inputs

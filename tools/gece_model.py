"""One bounded local-model turn in a private SezgiOS candidate. No model tools."""
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import tempfile
import time
from urllib.parse import urlsplit

if __package__:
    from . import local_backend
    from .gece_plan import read_queue
    from .yerel_ajan import DEFAULT_MODELS
else:
    import local_backend
    from gece_plan import read_queue
    from yerel_ajan import DEFAULT_MODELS


ROOT = Path(__file__).resolve().parents[1]
CONTRACT = {
    "mimar": 'Return {"design":"..."} with a small implementable design and independent acceptance example.',
    "gelistirici": 'Return {"files":[{"path":"...","content":"..."}]} containing the complete UTF-8 '
                   'text for EVERY authorized file, using actual newlines inside the decoded content.',
    "inceleyen": 'Read every candidate and the supplied independent gate results. Select an additional '
                 'edge case and derive its expected behavior. Return {"verdict":"ACCEPT" or "REJECT",'
                 '"rationale":"..."} with concrete observations. Reject mismatches or insufficient evidence.',
}


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def encode(value):
    return json.dumps(value, ensure_ascii=False, indent=2)


def source_paths(work, names):
    if not isinstance(names, list) or len(names) > 16:
        raise ValueError("Expected a bounded list of source files")
    paths = {}
    for name in names:
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_./-]*", name):
            raise ValueError("Invalid source path")
        path = work / name
        if (Path(name).as_posix() != name or any(part.startswith(".") for part in Path(name).parts)
                or path.resolve() != path or name.casefold() in {s.casefold() for s in paths}):
            raise ValueError("Unsafe or duplicate source path")
        if path.exists() and (not path.is_file() or path.stat().st_nlink != 1):
            raise ValueError("Expected a private regular file")
        paths[name] = path
    return paths


def post(port, path, data, deadline):
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise TimeoutError("Local model deadline reached")
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=remaining)
    try:
        conn.request("POST", path, body=encode(data).encode(), headers={"Content-Type": "application/json"})
        response = conn.getresponse()
        body = response.read(262145)
        if response.status != 200 or len(body) > 262144:
            raise RuntimeError(f"Local {path} failed (HTTP {response.status}, {len(body)} bytes)")
        return json.loads(body, object_pairs_hook=unique)
    except (http.client.HTTPException, RecursionError) as exc:
        raise ValueError(f"Invalid local response from {path}") from exc
    finally:
        conn.close()


def complete(role, folder, messages, deadline):
    profile = DEFAULT_MODELS[role]
    alias = local_backend.INKLING if profile == "inkling" else local_backend.LOCAL_ALIASES[profile]
    budget = {"mimar": 650, "gelistirici": 3300, "inceleyen": 750}[role]
    kwargs = {"reasoning_effort": "none"} if profile == "inkling" else {"enable_thinking": False}
    request = {"model": alias, "messages": messages, "temperature": 0.1, "max_tokens": budget,
               "response_format": {"type": "json_object"}, "chat_template_kwargs": kwargs}
    (folder / "request.json").write_text(encode(request), encoding="utf-8")
    with local_backend.backend(profile, private_dir=folder, deadline=deadline) as (base, actual):
        endpoint = urlsplit(base)
        if (actual != alias or endpoint.hostname != "127.0.0.1" or endpoint.port is None
                or base != f"http://127.0.0.1:{endpoint.port}/v1"):
            raise ValueError("Unexpected local endpoint or model alias")
        template = post(endpoint.port, "/apply-template", {"messages": messages, "chat_template_kwargs": kwargs}, deadline)
        if not isinstance(template, dict) or not isinstance(template.get("prompt"), str):
            raise ValueError("Invalid local prompt response")
        tokens = post(endpoint.port, "/tokenize", {"content": template["prompt"], "parse_special": True}, deadline)
        if (not isinstance(tokens, dict) or not isinstance(tokens.get("tokens"), list)
                or any(type(token) is not int for token in tokens["tokens"])):
            raise ValueError("Invalid local token response")
        count = len(tokens["tokens"])
        allowed = min(budget, 8192 - count - 64)
        if allowed < min(budget, 512):
            raise ValueError(f"Task exceeds the 8192-token window ({count} input tokens)")
        request["max_tokens"] = allowed
        (folder / "request.json").write_text(encode(request), encoding="utf-8")
        result = post(endpoint.port, "/v1/chat/completions", request, deadline)
    if not isinstance(result, dict) or result.get("model") != alias:
        raise ValueError("Unexpected response model")
    choices = result.get("choices")
    if not isinstance(choices, list) or len(choices) != 1 or not isinstance(choices[0], dict):
        raise ValueError("Expected one local model choice")
    choice = choices[0]
    message = choice.get("message")
    if not isinstance(message, dict):
        raise ValueError("Missing local model message")
    visible = message.get("content")
    if (message.get("tool_calls") or not isinstance(visible, str)
            or re.search(r"</?(?:think|analysis)>|<\|(?:channel|start)\|>", visible, re.I)):
        raise ValueError("Expected visible answer only")
    (folder / "response.txt").write_text(visible, encoding="utf-8")
    if choice.get("finish_reason") != "stop":
        raise ValueError("Incomplete local model answer")
    try:
        return json.loads(visible, object_pairs_hook=unique)
    except RecursionError as exc:
        raise ValueError("Local model answer nested too deeply") from exc


def short_answer(value, limit):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError("Missing or oversized answer")
    return value.strip()


def apply_files(reply, paths):
    if set(reply) != {"files"} or not isinstance(reply["files"], list):
        raise ValueError("Expected JSON files array")
    updates = {}
    for item in reply["files"]:
        if not isinstance(item, dict) or set(item) != {"path", "content"}:
            raise ValueError("Malformed file entry")
        name, content = item["path"], item["content"]
        if not isinstance(name, str) or name not in paths or name in updates:
            raise ValueError("Unexpected or duplicate output path")
        if not isinstance(content, str) or not content.strip() or "\0" in content:
            raise ValueError("Invalid file content")
        data = content.encode("utf-8")
        if len(data) > 48000:
            raise ValueError("File content too large")
        updates[name] = data
    if updates.keys() != paths.keys():
        raise ValueError("Missing authorized file")
    changes = {}
    for name, data in updates.items():
        path = paths[name]
        original = path.read_bytes() if path.exists() else None
        changes[name] = {"before": hashlib.sha256(original).hexdigest() if original is not None else None,
                         "after": hashlib.sha256(data).hexdigest(),
                         "outcome": "unchanged" if data == original else "written"}
        if data == original:
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
            temp.write(data)
        os.replace(temp.name, path)
    return changes


def ask(role, task, work, handoff, logdir, timeout=420):
    """Write one role's evidence and return design, observed file hashes, or verdict LF rationale."""
    if role not in CONTRACT or not 0 < timeout <= 900:
        raise ValueError("Unknown role or invalid timeout")
    deadline = time.monotonic() + timeout
    work, logdir = Path(work).absolute(), Path(logdir).absolute()
    if (any(root.resolve() != root or ROOT not in root.parents for root in (work, logdir))
            or not work.is_dir() or work == logdir or work in logdir.parents or logdir in work.parents):
        raise ValueError("Expected canonical private working directories")
    logdir.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix=role + "-", dir=logdir))
    paths = source_paths(work, task["files"])
    if not paths:
        raise ValueError("No authorized files")
    context = source_paths(work, task.get("context", []))
    sources = {}
    for name, path in {**context, **paths}.items():
        if not path.exists() and name in paths and role != "inceleyen":
            sources[name] = None
        else:
            if not path.is_file() or path.stat().st_size > 48000:
                raise ValueError(f"Missing or oversized source: {name}")
            sources[name] = path.read_text(encoding="utf-8")
    # Long test suites from already accepted modules can crowd the candidate out
    # of the 8192-token window. Their public contracts are pinned in this checkout.
    if sum(len(sources[name].encode("utf-8")) for name in context) > 8192:
        plan, _ = read_queue(work, (work / "gece/alfa.json").is_file())
        contracts = {name: item["prompt"] for item in plan["tasks"] for name in item["files"]}
        for name in context:
            sources[name] = {"accepted_api": contracts[name],
                             "sha256": hashlib.sha256(context[name].read_bytes()).hexdigest()}
    rules = "\n".join((ROOT / name).read_text(encoding="utf-8") for name in ("AGENTS.md", "AGENTS.en.md"))
    instruction = CONTRACT[role]
    if role == "inceleyen" and isinstance(handoff, dict) and handoff.get("stage") == "source_review":
        instruction = ('Read the candidate before execution. Check its contract, ranges, safety and an '
                       'independently chosen input. No test has run yet. ACCEPT means ready for sandbox '
                       'tests. Return {"verdict":"ACCEPT" or "REJECT","rationale":"specific findings"}.')
    system = ("You are the " + role + " in SezgiOS. Use the supplied task, sources and gate observations. "
              "No tools. Never claim to have run commands. Return one JSON object. "
              "Give only the final visible answer. " + instruction + "\n" + rules)
    prompt = encode({"task": task, "sources": sources, "handoff": handoff})
    if len(prompt.encode()) > 64000:
        raise ValueError("Oversized local task packet")
    reply = complete(role, folder, [{"role": "system", "content": system}, {"role": "user", "content": prompt}], deadline)
    if not isinstance(reply, dict):
        raise ValueError("Expected a role result object")
    if role == "mimar" and set(reply) == {"design"}:
        return short_answer(reply["design"], 5000)
    if role == "inceleyen" and set(reply) == {"verdict", "rationale"} and reply["verdict"] in ("ACCEPT", "REJECT"):
        return reply["verdict"] + "\n" + short_answer(reply["rationale"], 5000)
    if role == "gelistirici":
        changes = encode(apply_files(reply, source_paths(work, task["files"])))
        (folder / "changes.json").write_text(changes, encoding="utf-8")
        return changes
    raise ValueError("Unexpected role result schema")

"""Fetch pinned source text and validate the seed dataset without executing servers."""
import argparse
import ast
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent


def load(root, name):
    return json.loads((root / name).read_text())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(rows, label):
    ids = [row["id"] for row in rows]
    require(len(ids) == len(set(ids)), f"duplicate {label} IDs")
    return {row["id"]: row for row in rows}


def safe_target(root, relative):
    p = PurePosixPath(relative)
    require(not p.is_absolute() and ".." not in p.parts and "\\" not in relative,
            "invalid local source path")
    target = (root / relative).resolve()
    require(target.is_relative_to(root.resolve()), "source path escapes dataset")
    return target


def validate_metadata(root=ROOT):
    catalog = load(root, "catalog.json")
    require(catalog["schema_version"] == 1, "unsupported schema")
    servers = unique(catalog["servers"], "server")
    tools = unique(catalog["tools"], "tool")
    contracts = unique(load(root, "contracts.json"), "contract")
    tasks = unique(load(root, "tasks.json"), "task")
    for server in servers.values():
        require(re.fullmatch(r"[0-9a-f]{40}", server["revision"]), "source revision must be pinned")
        require(server["repository"].startswith("https://github.com/"), "unsupported repository")
        repo = server["repository"].removeprefix("https://github.com/")
        require(re.fullmatch(r"[\w.-]+/[\w.-]+", repo), "invalid repository")
        paths = set()
        for file in server["files"]:
            require(file["path"] not in paths, "duplicate source path")
            paths.add(file["path"])
            safe_target(root, file["local_path"])
            require(re.fullmatch(r"[0-9a-f]{64}", file["sha256"]), "invalid source hash")
            expected = f"https://raw.githubusercontent.com/{repo}/{server['revision']}/{file['path']}"
            require(file["url"] == expected, "source URL is not pinned to the declared revision")
            if server["license"] is None:
                require(file["local_path"].startswith(".cache/"), "unlicensed source must stay in the local cache")
        if server["license"] == "MIT":
            require("LICENSE" in paths, "retained MIT sources need their license")
    for tool in tools.values():
        require(tool["server_id"] in servers, "unknown tool server")
        for ref in tool["evidence"]:
            require(ref["server_id"] == tool["server_id"], "tool evidence server mismatch")
            files = servers[ref["server_id"]]["files"]
            require(ref["path"] in {f["path"] for f in files}, "missing tool evidence file")
            start, end = ref["lines"]
            require(1 <= start <= end, "invalid evidence range")
    for contract in contracts.values():
        require(all(t in tools for t in contract["tools"]), "unknown contract tool")
        require(contract["requires"] and contract["ensures"] and contract["evidence_required"],
                "contract lacks obligations or evidence requirements")
        require(contract["unknown_when"], "contract needs an incomplete-evidence condition")
        if "model_reference" in contract:
            require((root / contract["model_reference"]).is_file(), "missing formal model")
    for task in tasks.values():
        require(task["tool_id"] in tools, "unknown task tool")
        tool = tools[task["tool_id"]]
        params = {p["name"]: p for p in tool["parameters"]}
        require(set(task["arguments"]) <= set(params), "task supplies unknown parameters")
        require(all(p["name"] in task["arguments"] for p in params.values() if p["required"]),
                "task lacks a required parameter")
        require(bool(task["contract_ids"]), "task has no security contract")
        for cid in task["contract_ids"]:
            require(cid in contracts, "unknown task contract")
            require(task["tool_id"] in contracts[cid]["tools"], "contract does not apply to task tool")
        require(task["execution_status"] == "not-run", "seed tasks need explicit unexecuted status")
    return catalog, {"servers": len(servers), "tools": len(tools), "contracts": len(contracts), "tasks": len(tasks)}


def validate_sources(root=ROOT):
    catalog, counts = validate_metadata(root)
    sources = {}
    for server in catalog["servers"]:
        for file in server["files"]:
            path = safe_target(root, file["local_path"])
            require(path.is_file(), f"missing source {file['local_path']}; run fetch")
            raw = path.read_bytes()
            require(hashlib.sha256(raw).hexdigest() == file["sha256"], f"hash mismatch: {file['local_path']}")
            sources[server["id"], file["path"]] = raw.decode("utf-8")
    for tool in catalog["tools"]:
        for ref in tool["evidence"]:
            lines = sources[ref["server_id"], ref["path"]].splitlines()
            require(ref["lines"][1] <= len(lines), "source evidence range exceeds file")
        primary = tool["evidence"][0]
        source = sources[primary["server_id"], primary["path"]]
        if primary["path"].endswith(".py"):
            definitions = [n for n in ast.walk(ast.parse(source))
                           if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == tool["name"]]
            require(len(definitions) == 1, "tool definition missing or ambiguous")
            node = definitions[0]
            require([node.lineno, node.end_lineno] == primary["lines"], "tool source span mismatch")
            require([a.arg for a in node.args.args] == [p["name"] for p in tool["parameters"]], "parameter extraction mismatch")
        else:
            start, end = primary["lines"]
            require(f'name: "{tool["name"]}"' in "\n".join(source.splitlines()[start-1:end]),
                    "TypeScript registration missing from cited span")
    return {**counts, "source_files_verified": len(sources), "upstream_servers_executed": 0}


def fetch(root=ROOT):
    catalog, _ = validate_metadata(root)
    downloaded = 0
    for server in catalog["servers"]:
        for file in server["files"]:
            target = safe_target(root, file["local_path"])
            if target.exists():
                require(hashlib.sha256(target.read_bytes()).hexdigest() == file["sha256"],
                        f"existing source differs; inspect before replacing {target}")
                continue
            with urlopen(file["url"], timeout=30) as response:
                raw = response.read()
            require(hashlib.sha256(raw).hexdigest() == file["sha256"], "downloaded source hash mismatch")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
            downloaded += 1
    return {"downloaded": downloaded, **validate_sources(root)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("fetch", "validate"))
    args = parser.parse_args()
    print(json.dumps(fetch() if args.action == "fetch" else validate_sources(), indent=2))


if __name__ == "__main__":
    main()

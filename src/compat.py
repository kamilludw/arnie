"""Compare two complete reports from this driver's checked API reader."""
import json
import subprocess
import sys


def read(path):
    child = subprocess.run([sys.argv[1], "--compat-api", path], stdout=subprocess.PIPE)
    if child.returncode:
        sys.exit(2)
    return json.loads(child.stdout)


def pairs(old, new, key):
    before = {key(item): item for item in old}
    after = {key(item): item for item in new}
    for name in sorted(before.keys() | after.keys()):
        yield name, before.get(name), after.get(name)


def qualified(symbol):
    module = symbol["module"]
    return ("" if module == "." else module.replace("/", ".") + ".") + symbol["name"]


def types(items):
    return "(" + ", ".join(items) + ")"


def signature(symbol):
    parameters = types(p["type"] for p in symbol["params"])
    results = symbol["results"]
    return parameters + " -> " + (results[0] if len(results) == 1 else types(results))


def compare_call(name, old, new):
    if old["effect"] != new["effect"]:
        direction = "DO IT -> pure" if old["effect"] else "pure -> DO IT"
        yield f"breaking {name} effect {direction}"
    before, after = signature(old), signature(new)
    if before != after:
        yield f"breaking {name} signature {before} => {after}"


def compare_symbol(name, old, new):
    if old is None:
        yield f"additive {name} {new['kind']} added"
    elif new is None:
        yield f"breaking {name} {old['kind']} removed"
    elif old["kind"] != new["kind"]:
        yield f"breaking {name} kind {old['kind']} -> {new['kind']}"
    elif old["kind"] == "constant":
        if old["type"] != new["type"]:
            yield f"breaking {name} type {old['type']} -> {new['type']}"
    elif old["kind"] == "function":
        yield from compare_call(name, old, new)
    else:
        group, label = {"record": ("fields", "field"), "interface": ("methods", "method"),
                        "enum": ("variants", "case")}[old["kind"]]
        for member, a, b in pairs(old[group], new[group], lambda item: item["name"]):
            path = name + "." + member
            if a is None or b is None:
                change = "added" if a is None else "removed"
                yield f"breaking {path} {label} {change}"
            elif label == "method":
                yield from compare_call(path, a, b)
            elif label == "case" and a["payload"] != b["payload"]:
                yield f"breaking {path} payload {types(a['payload'])} -> {types(b['payload'])}"
            elif label == "field" and a["type"] != b["type"]:
                yield f"breaking {path} field {a['type']} -> {b['type']}"


def metadata(report):
    values = {}
    for owner, target, interval in sorted(report["requirements"]):
        prefix = owner + "." if owner else ""
        values.setdefault("require " + prefix + target, []).append(interval)
    for package, version in report["selected"]:
        values["selected " + package] = [version]
    return {key: ", ".join(items) for key, items in values.items()}


def compare(old, new):
    if old["module"] != new["module"]:
        yield f"breaking module {old['module'] or '-'} -> {new['module'] or '-'}"
    before_assets, after_assets = set(old["assets"]), set(new["assets"])
    for path in sorted(before_assets ^ after_assets):
        change = "added" if path in after_assets else "removed"
        yield f"metadata asset {path} {change}"
    a, b = metadata(old), metadata(new)
    for key in sorted(a.keys() | b.keys()):
        if a.get(key) != b.get(key):
            yield f"metadata {key} {a.get(key, '-')} -> {b.get(key, '-')}"
    for name, before, after in pairs(old["symbols"], new["symbols"], qualified):
        yield from compare_symbol(name, before, after)


try:
    breaking = False
    for line in compare(read(sys.argv[2]), read(sys.argv[3])):
        print(line)
        breaking |= line.startswith("breaking ")
    sys.exit(int(breaking))
except (OSError, ValueError) as error:
    print("compat:", error, file=sys.stderr)
    sys.exit(2)

"""Inventory ordinary discovery, then run only the reviewed legacy cases."""
import json
import os
from pathlib import Path
import sys
import unittest


def classify(names, groups):
    assigned = {}
    for group, modules in groups.items():
        for module in modules:
            if group == "legacy" and (module.startswith("test_rehearsal") or
                                      module in ("test_discovery_replay", "test_history_replay")):
                raise ValueError("recursive rehearsal assignment: " + module)
            if module in assigned:
                raise ValueError("duplicated module: " + module)
            assigned[module] = group
    if set(names) - assigned.keys():
        raise ValueError(("unclassified modules", set(names) - assigned.keys()))
    if assigned.keys() - set(names):
        raise ValueError(("stale modules", assigned.keys() - set(names)))
    return assigned


def cases(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from cases(item)
        else:
            yield item


class Results(unittest.TextTestResult):
    def __init__(self, *args):
        super().__init__(*args)
        self.passed = []

    def addSuccess(self, test):
        self.passed.append(test.id())
        super().addSuccess(test)


def destination(test, group):
    module = test.id().split(".")[0]
    if group == "rehearsal":
        # Only the ordinary discovery parent may launch another full rehearsal.
        if (module == "test_make_replay" or test.id() in {
                "test_history_replay.HistoryReplay.test_failed_script",
                "test_discovery_replay.DiscoveryReplay.test_inventory"}):
            return "assembled"
        return "outer"
    if group == "checkout" and module != "test_incremental":
        return "assembled"
    if module == "test_docs":
        return "both"
    if group in ("legacy", "uppercase") or module == "test_incremental":
        return "original"
    raise ValueError(("unknown discovery destination", test.id(), group))


def run(mode="legacy"):
    os.environ["ARNIE_DISCOVERY_REPLAY"] = "1"
    sys.path.insert(0, str(Path.cwd()))
    modules = json.loads(Path("tests/discovery_groups.json").read_bytes())
    assigned = classify([p.stem for p in Path("tests").glob("test_*.py")], modules)
    groups = {name: [] for name in modules}
    selected = unittest.TestSuite()
    outer = []
    expected = []
    for test in cases(unittest.defaultTestLoader.discover("tests", "test_*.py")):
        group = assigned[test.id().split(".")[0]]
        groups[group].append(test.id())
        target = group if mode == "legacy" else destination(test, group)
        if target == "outer":
            outer.append(test.id())
        if target in (mode, "both"):
            expected.append(test.id())
            selected.addTest(test)
    all_ids = [name for ids in groups.values() for name in ids]
    if len(all_ids) != len(set(all_ids)) or set(assigned) != {s.split(".")[0] for s in all_ids}:
        raise ValueError("duplicate or missing discovered tests")
    if mode == "legacy" and expected != groups["legacy"]:
        raise ValueError("legacy selection changed")
    if not expected or not set(outer) <= set(groups["rehearsal"]):
        raise ValueError("invalid discovery selection")
    result = unittest.TextTestRunner(resultclass=Results).run(selected)
    if not result.wasSuccessful() or result.passed != expected:
        raise SystemExit(mode + " discovery replay incomplete")
    report = dict(groups=groups, passed=result.passed)
    if mode != "legacy":
        report["outer"] = outer
    Path("build/discovery.json").write_text(json.dumps(report))


if __name__ == "__main__":
    run({(): "legacy", ("--assembled",): "assembled", ("--original",): "original"}[tuple(sys.argv[1:])])

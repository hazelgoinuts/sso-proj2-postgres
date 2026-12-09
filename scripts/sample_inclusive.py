#!/usr/bin/env python3
"""Inclusive sample counts per function from a macOS `sample` call-tree report.

A function's inclusive count is the number of samples whose stack contains it
(recursion counted once). Prints the share of all samples of the thread.
Usage: scripts/sample_inclusive.py <file.sample.txt> [func ...]
"""
import re, sys
from collections import Counter

LINE = re.compile(r"^(?P<indent>[ +!:|]*)(?P<count>\d+) (?P<func>\S+)  \(in (?P<lib>[^)]+)\)")


def parse(path):
    nodes = []  # (depth, count, func)
    in_tree = False
    with open(path) as f:
        for line in f:
            if line.startswith("Call graph:"):
                in_tree = True
                continue
            if in_tree and line.startswith("Total number in stack"):
                break
            m = LINE.match(line) if in_tree else None
            if m:
                nodes.append((len(m["indent"]), int(m["count"]), m["func"]))
    return nodes


def inclusive(nodes):
    inc = Counter()
    stack = []  # (depth, func)
    for depth, count, func in nodes:
        while stack and stack[-1][0] >= depth:
            stack.pop()
        if func not in {f for _, f in stack}:
            inc[func] += count
        stack.append((depth, func))
    return inc


if __name__ == "__main__":
    nodes = parse(sys.argv[1])
    inc = inclusive(nodes)
    total = inc.get("PostgresMain") or max(inc.values())
    funcs = sys.argv[2:] or [f for f, _ in inc.most_common(40)]
    print(f"total (PostgresMain) = {total}")
    for f in funcs:
        print(f"{inc.get(f, 0):7d} {inc.get(f, 0) / total:6.1%}  {f}")

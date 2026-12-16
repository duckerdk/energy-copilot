#!/usr/bin/env python3
"""Development-only, deterministic index of Git-tracked source; no dependencies."""
import argparse
import ast
import hashlib
import json
import posixpath
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "CODE_MAP.json"
EXTENSIONS = {".py", ".js", ".mjs", ".cjs", ".gs", ".html", ".css", ".sql"}
SKIP = {"node_modules", "vendor", ".venv", "venv", "dist", "build", "__pycache__", "archive", "datasheets"}
SELF = "scripts/update_code_map.py"
JS_DECL = re.compile(r"(?m)^\s*(?:export\s+(?:default\s+)?)?(?:async\s+)?(?:function\s*\*?\s*|class\s+)([A-Za-z_$][\w$]*)")
JS_ARROW = re.compile(r"(?m)^\s*(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s+)?(?:\([^;\n]*?\)|[\w$]+)\s*=>")
JS_IMPORT = re.compile(r"""(?m)(?:^\s*(?:import|export)\s+(?:[^;'"]*?\s+from\s*)?|\b(?:import|require)\s*\(\s*)['"]([^'"\n]+)['"]""")
HTML_ID = re.compile(r"""\bid\s*=\s*['"]([\w:.-]+)['"]""", re.I)
HTML_REF = re.compile(r"""<(?:script|link)\b[^>]*?\b(?:src|href)\s*=\s*['"]([^'"\n]+)['"]""", re.I)
SQL_DECL = re.compile(r"\bCREATE\s+(?:UNIQUE\s+)?(?:TABLE|VIEW|INDEX|TRIGGER)\s+(?:IF\s+NOT\s+EXISTS\s+)?[\x60\"\[]?([\w.]+)", re.I)


def tracked():
    raw = subprocess.check_output(["git", "ls-files", "-z", "--cached"], cwd=ROOT)
    paths = sorted(set(raw.decode("utf-8").split("\0")) - {""})
    return [p for p in paths if p != SELF and PurePosixPath(p).suffix.lower() in EXTENSIONS
            and not set(PurePosixPath(p).parts) & SKIP and (ROOT / p).is_file()
            and not (ROOT / p).is_symlink()]


def python_symbols(text, path):
    try:
        tree = ast.parse(text, filename=path)
    except SyntaxError:
        # Python 3.14 permits unparenthesized exception tuples without an alias.
        # On older development interpreters, normalize only this syntax for AST
        # inspection, retaining line positions and original bytes for the hash.
        compatible = re.sub(
            r"(?m)^(\s*except\s+)([\w.]+(?:\s*,\s*[\w.]+)+)(\s*:)",
            r"\1(\2)\3",
            text,
        )
        tree = ast.parse(compatible, filename=path)
    symbols, refs = [], []

    def walk(node, scope=""):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                name = scope + child.name
                # Nested functions belong to their containing symbol.
                if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    symbols.append((name, child.lineno))
                if isinstance(child, ast.ClassDef):
                    walk(child, name + ".")
            else:
                walk(child, scope)

    walk(tree)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            refs.extend((name.name, 0) for name in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                refs.append((node.module, node.level))
            elif node.level:
                refs.extend((name.name, node.level) for name in node.names)
    return symbols, refs


def resolve_python(path, ref, level, known):
    parts = ref.replace(".", "/")
    if level:
        parent = PurePosixPath(path).parent
        for _ in range(level - 1):
            parent = parent.parent
        candidates = [str(parent / parts)]
    else:
        candidates = [parts]
    for base in candidates:
        for target in (base + ".py", base + "/__init__.py"):
            if target in known:
                return target
    return None


def resolve_web(path, ref, known):
    ref = ref.split("?", 1)[0].split("#", 1)[0]
    if not ref or ":" in ref or ref.startswith("//"):
        return None
    if ref.startswith("/"):
        candidates = ["public/" + ref.lstrip("/"), ref.lstrip("/")]
    else:
        candidates = [posixpath.normpath(posixpath.join(posixpath.dirname(path), ref))]
    for base in candidates:
        for target in (base, base + ".js", base + ".mjs", base + "/index.js"):
            if target in known:
                return target
    return None


def matches(pattern, text):
    return [(m.group(1), text.count("\n", 0, m.start(1)) + 1) for m in pattern.finditer(text)]


def record(path, known):
    data = (ROOT / path).read_bytes()
    text = data.decode("utf-8-sig")
    suffix = PurePosixPath(path).suffix.lower()
    symbols, refs = [], []
    if suffix == ".py":
        symbols, imports = python_symbols(text, path)
        refs = [resolve_python(path, name, level, known) for name, level in imports]
    elif suffix in {".js", ".mjs", ".cjs", ".gs", ".html"}:
        # Text-based candidates, not a JS parser or a complete call graph.
        symbols = matches(JS_DECL, text) + matches(JS_ARROW, text)
        refs = [resolve_web(path, m.group(1), known) for m in JS_IMPORT.finditer(text)]
        if suffix == ".html":
            symbols += matches(HTML_ID, text)
            refs += [resolve_web(path, m.group(1), known) for m in HTML_REF.finditer(text)]
    elif suffix == ".sql":
        symbols = matches(SQL_DECL, text)
    entry = {"path": path, "hash": hashlib.sha256(data).hexdigest()[:16]}
    if symbols:
        entry["symbols"] = sorted(set(symbols), key=lambda x: (x[1], x[0]))
    dependencies = sorted({ref for ref in refs if ref})
    if dependencies:
        entry["imports"] = dependencies
    return entry


def generate():
    paths = tracked()
    known = set(paths)
    header = '{"schema":1,"notes":"Python AST; JS/HTML/SQL candidate matches; static local imports only; CSS paths; line numbers are 1-based.","files":[\n'
    rows = [json.dumps(record(p, known), ensure_ascii=False, separators=(",", ":")) for p in paths]
    return header + ",\n".join(rows) + "\n]}\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="fail if committed index is stale")
    mode.add_argument("--find", help="print only matching paths, symbol locations or local import references")
    args = parser.parse_args()
    if args.find is not None:
        query = args.find.casefold()
        if not query:
            parser.error("--find needs a nonempty search term")
        for entry in json.loads(OUT.read_text(encoding="utf-8"))["files"]:
            path = entry["path"]
            hits = [(name, line) for name, line in entry.get("symbols", []) if query in name.casefold()]
            refs = [ref for ref in entry.get("imports", []) if query in ref.casefold()]
            if query in path.casefold():
                print(path)
            for name, line in hits:
                print(f"{path}:{line}: {name}")
            for ref in refs:
                print(f"{path}: imports {ref}")
        return 0
    content = generate()
    if args.check:
        if not OUT.exists() or OUT.read_bytes() != content.encode("utf-8"):
            print("CODE_MAP.json stale. Run python3 scripts/update_code_map.py and commit the result.", file=sys.stderr)
            return 1
        print("CODE_MAP.json is current.")
    else:
        OUT.write_bytes(content.encode("utf-8"))
        print(f"Generated CODE_MAP.json ({len(json.loads(content)['files'])} source files).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

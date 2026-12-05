import sys
from typing import List, Optional, Tuple

from . import rules
from .encode import encode_form
from .lar import check_rows
from .loader import base_name, load_rows, read_text
from .model import InputError, count_errors, render_json, render_text


def parse_lar(args: List[str]) -> Optional[Tuple[str, bool]]:
    as_json = False
    paths: List[str] = []
    for arg in args:
        if arg == "--json" and not as_json:
            as_json = True
        elif arg == "" or arg.startswith("-"):
            return None
        else:
            paths.append(arg)
    return (paths[0], as_json) if len(paths) == 1 else None


def main(argv: List[str]) -> int:
    command = argv[0] if argv else ""
    args = argv[1:]
    lar_args = parse_lar(args) if command == "lar" else None
    encode_ok = command == "encode" and len(args) == 1 and args[0] != "" and not args[0].startswith("-")
    if lar_args is None and not encode_ok:
        sys.stderr.write(rules.USAGE + chr(10))
        return 2
    try:
        if lar_args is not None:
            path, as_json = lar_args
            rows = load_rows(read_text(path), base_name(path))
            findings = check_rows(rows)
            sys.stdout.write(render_json(findings, len(rows)) if as_json else render_text(findings, len(rows)))
            return 1 if count_errors(findings) else 0
        sys.stdout.write(encode_form(read_text(args[0]), args[0]))
        return 0
    except InputError as exc:
        sys.stderr.write("error: %s%s" % (exc, chr(10)))
        return 2


def main_cli() -> int:
    return main(sys.argv[1:])

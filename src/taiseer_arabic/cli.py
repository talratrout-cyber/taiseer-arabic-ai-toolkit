"""Command line: ``taiseer-arabic validate|verify|dialect``."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .saudi import dialect_profile
from .sources import claims_from_json, verify_claims
from .validation import validate_text


def _read(path: str) -> str:
    return sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="taiseer-arabic", description="Arabic AI content checks.")
    sub = p.add_subparsers(dest="cmd", required=True)

    v = sub.add_parser("validate", help="Check Arabic text quality.")
    v.add_argument("file", help="UTF-8 text file, or - for stdin")
    v.add_argument("--digits", choices=["any", "western", "arabic-indic"], default="any")
    v.add_argument("--no-diacritics", action="store_true", help="Flag diacritics.")
    v.add_argument("--no-spelling", action="store_true", help="Skip the MSA spelling checks.")

    s = sub.add_parser("verify", help="Check claims against their sources (JSON).")
    s.add_argument("file", help="claims JSON file (see examples/claims.json)")

    d = sub.add_parser("dialect", help="Count Saudi / Egyptian / Levantine markers.")
    d.add_argument("file", help="UTF-8 text file, or - for stdin")

    args = p.parse_args(argv)
    if args.cmd == "validate":
        report = validate_text(
            _read(args.file),
            digits=args.digits,
            allow_diacritics=not args.no_diacritics,
            spelling=not args.no_spelling,
        )
        out, code = report.as_dict(), 0 if report.ok else 1
    elif args.cmd == "verify":
        report = verify_claims(claims_from_json(json.loads(_read(args.file))))
        out, code = report.as_dict(), 0 if report.summary["unsupported"] == 0 else 1
    else:
        out, code = dialect_profile(_read(args.file)).as_dict(), 0

    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())

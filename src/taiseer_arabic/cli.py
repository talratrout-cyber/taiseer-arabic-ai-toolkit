"""Command line: ``taiseer-arabic validate|verify|dialect|translationese``.

Exit codes: 0 = passed, 1 = checks found problems, 2 = the input could not be
read (missing file, bad encoding, invalid JSON). Errors are printed as JSON on
stderr: ``{"error": "...", "message": "..."}``.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .saudi import dialect_profile
from .sources import claims_from_json, verify_claims
from .translationese import count_translationese_patterns
from .validation import DIGIT_STYLES, validate_text


class InputError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _read(path: str) -> str:
    """Read UTF-8 text from a file or stdin; a leading byte-order mark is dropped."""
    try:
        if path == "-":
            data = sys.stdin.buffer.read()
        else:
            data = Path(path).read_bytes()
    except FileNotFoundError:
        raise InputError("file_not_found", f"No such file: {path}") from None
    except OSError as e:
        raise InputError("unreadable_file", f"Cannot read {path}: {e.strerror}") from None
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise InputError("not_utf8", f"{path} is not UTF-8 text. Save it as UTF-8 and try again.") from None


def _utf8(stream) -> None:
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")


def _emit(obj: dict, stream) -> None:
    _utf8(stream)
    print(json.dumps(obj, ensure_ascii=False, indent=2), file=stream)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="taiseer-arabic", description="Checks for Arabic AI output: everyday Saudi and formal Saudi Arabic.")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    v = sub.add_parser("validate", help="Check Arabic text quality.")
    v.add_argument("file", help="UTF-8 text file, or - for stdin")
    v.add_argument("--target", choices=["saudi", "formal"], default=None,
                   help="saudi = everyday Saudi Arabic; formal = formal Saudi MSA (letters, e-mails).")
    v.add_argument("--digits", choices=DIGIT_STYLES, default="any")
    v.add_argument("--no-diacritics", action="store_true", help="Flag diacritics.")
    spell = v.add_mutually_exclusive_group()
    spell.add_argument("--no-spelling", action="store_true", help="Skip the MSA spelling suggestions.")
    spell.add_argument("--spelling", action="store_true", help="Run the MSA spelling suggestions even with --target saudi.")

    s = sub.add_parser("verify", help="Check claims against their sources (JSON).")
    s.add_argument("file", help="claims JSON file (see examples/claims.json)")
    s.add_argument("--strict", action="store_true",
                   help="Fail unless every claim is supported (default: fail on unsupported or weak).")

    d = sub.add_parser("dialect", help="Count Saudi, non-Saudi and shared dialect words (quotes ignored).")
    d.add_argument("file", help="UTF-8 text file, or - for stdin")
    d.add_argument("--include-quotes", action="store_true", help="Also count words inside quotes.")

    t = sub.add_parser("translationese", help="Count selected formal Arabic phrases without judging them.")
    t.add_argument("file", help="UTF-8 text file, or - for stdin")

    args = p.parse_args(argv)
    try:
        if args.cmd == "validate":
            spelling = False if args.no_spelling else (True if args.spelling else None)
            report = validate_text(
                _read(args.file),
                target=args.target,
                digits=args.digits,
                allow_diacritics=not args.no_diacritics,
                spelling=spelling,
            )
            out, code = report.as_dict(), 0 if report.ok else 1
        elif args.cmd == "verify":
            try:
                data = json.loads(_read(args.file))
                claims = claims_from_json(data)
            except json.JSONDecodeError as e:
                raise InputError("invalid_json", f"{args.file}: invalid JSON at line {e.lineno}, column {e.colno}.") from None
            except (KeyError, TypeError, ValueError, AttributeError) as e:
                raise InputError("invalid_claims", f"{args.file}: not a list of claims as in examples/claims.json ({e}).") from None
            report = verify_claims(claims)
            summary = report.summary
            if args.strict:
                failed = sum(n for k, n in summary.items() if k != "supported")
            else:
                failed = summary["unsupported"] + summary["weak"]
            out, code = report.as_dict(), 0 if failed == 0 else 1
        elif args.cmd == "dialect":
            out, code = dialect_profile(_read(args.file), include_quotes=args.include_quotes).as_dict(), 0
        else:
            out, code = count_translationese_patterns(_read(args.file)), 0
    except InputError as e:
        _emit({"error": e.code, "message": str(e)}, sys.stderr)
        return 2

    _emit(out, sys.stdout)
    return code


if __name__ == "__main__":
    raise SystemExit(main())

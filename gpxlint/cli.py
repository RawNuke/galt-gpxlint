# Author: RawNuke
# Copyright (c) 2026 RawNuke. All rights reserved.

"""The command-line interface of gpxlint."""

import argparse
import json
import sys
from typing import List, Optional, Tuple
from xml.etree import ElementTree

from .linter import LintResult, _is_gpx_root, lint

EXIT_OK = 0
EXIT_ISSUES = 1
EXIT_INPUT_ERROR = 2

RULES_HELP = """\
rules:
  missing-version      error    gpx has no version attribute
  unexpected-version   warning  version is not '1.0' or '1.1'
  missing-creator      error    gpx has no creator attribute
  missing-coordinate   error    a point has no lat or no lon attribute
  bad-coordinate       error    lat or lon is not a number
  lat-out-of-range     error    lat is not within -90 to 90
  lon-out-of-range     error    lon is not within -180 to 180
  bad-elevation        error    the ele text is not a decimal number
  bad-time             error    the time text is not a valid xsd dateTime
  bad-fix              error    the fix text is not none, 2d, 3d, dgps, pps
  bad-sat              error    the sat text is not a non-negative integer
  empty-gpx            warning  the file has no wpt, no rte, and no trk

exit codes:
  0  no errors (warnings are allowed without --strict)
  1  at least one error, or at least one warning with --strict
  2  usage error, unreadable file, XML that does not parse, or a root
     element that is not gpx in the GPX 1.1 or 1.0 namespace
"""


def build_parser() -> argparse.ArgumentParser:
    """Create the argument parser for the gpxlint command."""
    parser = argparse.ArgumentParser(
        prog="python3 -m gpxlint",
        description=(
            "Lint one GPX 1.1 or GPX 1.0 file. Report structural issues "
            "with a rule code, a severity, and a location."
        ),
        epilog=RULES_HELP,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "file",
        metavar="FILE",
        help="the GPX file to check, or '-' to read from standard input",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="treat warnings as errors; any warning makes the exit code 1",
    )
    parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="output format (default: text)",
    )
    return parser


def read_input(file_path: str) -> Tuple[Optional[bytes], Optional[str]]:
    """Read the input as bytes. Return (data, error_message)."""
    if file_path == "-":
        return sys.stdin.buffer.read(), None
    try:
        with open(file_path, "rb") as handle:
            return handle.read(), None
    except OSError as error:
        return None, "cannot read file: %s" % error


def parse_tree(data: bytes) -> Tuple[Optional[ElementTree.Element], Optional[str]]:
    """Parse the XML. Return (root, error_message)."""
    try:
        root = ElementTree.fromstring(data)
    except ElementTree.ParseError as error:
        return None, "XML does not parse: %s" % error
    if not _is_gpx_root(root):
        return None, (
            "root element %r is not a gpx element in a GPX 1.1 or 1.0 "
            "namespace" % root.tag
        )
    return root, None


def format_text(result: LintResult, ok: bool) -> str:
    """Render the issues in the text format.

    ok is True when the run has no errors and no warnings under
    --strict. The OK line prints only in that case.
    """
    lines = [
        "%s: %s: %s: %s" % (
            issue.location, issue.severity, issue.code, issue.message
        )
        for issue in result.issues
    ]
    if ok:
        lines.append("OK: GPX is valid")
    return "\n".join(lines) + "\n"


def format_json(result: LintResult) -> str:
    """Render the result as one deterministic JSON object."""
    document = {
        "summary": {
            "version": result.version,
            "creator": result.creator,
            "waypoint_count": result.waypoint_count,
            "route_count": result.route_count,
            "track_count": result.track_count,
            "track_point_count": result.track_point_count,
            "error_count": result.error_count,
            "warning_count": result.warning_count,
        },
        "issues": [
            {
                "severity": issue.severity,
                "code": issue.code,
                "location": issue.location,
                "message": issue.message,
            }
            for issue in result.issues
        ],
    }
    return json.dumps(document, indent=2) + "\n"


def main(argv: Optional[List[str]] = None) -> int:
    """Run the command. Return the process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)

    data, read_error = read_input(args.file)
    if read_error is not None:
        print("gpxlint: error: %s" % read_error, file=sys.stderr)
        return EXIT_INPUT_ERROR

    root, parse_error = parse_tree(data)
    if parse_error is not None:
        print("gpxlint: error: %s" % parse_error, file=sys.stderr)
        return EXIT_INPUT_ERROR

    result = lint(root)

    if result.error_count > 0:
        exit_code = EXIT_ISSUES
    elif args.strict and result.warning_count > 0:
        exit_code = EXIT_ISSUES
    else:
        exit_code = EXIT_OK

    if args.format == "json":
        sys.stdout.write(format_json(result))
    else:
        sys.stdout.write(format_text(result, ok=exit_code == EXIT_OK))
    return exit_code

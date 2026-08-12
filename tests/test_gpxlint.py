# Author: RawNuke
# Copyright (c) 2026 RawNuke. All rights reserved.

"""Acceptance tests for gpxlint. Every brief acceptance test is a test here."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

WORKSPACE = Path(__file__).resolve().parents[1]
GPX_11 = "http://www.topografix.com/GPX/1/1"
GPX_10 = "http://www.topografix.com/GPX/1/0"


def run(args, stdin_bytes=None):
    """Run the real CLI. Return (exit_code, stdout, stderr)."""
    completed = subprocess.run(
        [sys.executable, "-m", "gpxlint"] + args,
        input=stdin_bytes,
        capture_output=True,
        cwd=str(WORKSPACE),
    )
    return (
        completed.returncode,
        completed.stdout.decode("utf-8", errors="replace"),
        completed.stderr.decode("utf-8", errors="replace"),
    )


def gpx(head, body):
    """Wrap a gpx header and body in an XML document."""
    return '<?xml version="1.0" encoding="UTF-8"?><gpx %s>%s</gpx>' % (head, body)


def write_gpx(tmp_path, text):
    """Write one GPX string to a temp file and return its path."""
    path = tmp_path / "track.gpx"
    path.write_text(text, encoding="utf-8")
    return str(path)


def test_valid_gpx_reports_ok_and_exits_0(tmp_path):
    document = gpx(
        'version="1.1" creator="gpxlint-test" xmlns="%s"' % GPX_11,
        "<trk><trkseg><trkpt lat=\"45.0\" lon=\"7.0\">"
        "<ele>200.5</ele><time>2026-08-13T12:00:00Z</time>"
        "</trkpt></trkseg></trk>",
    )
    path = write_gpx(tmp_path, document)
    code, stdout, stderr = run([path])
    assert code == 0
    assert stderr == ""
    assert "OK: GPX is valid" in stdout
    assert "error:" not in stdout
    assert "warning:" not in stdout


def test_lat_out_of_range_reports_rule_and_location(tmp_path):
    document = gpx(
        'version="1.1" creator="t" xmlns="%s"' % GPX_11,
        "<trk><trkseg><trkpt lat=\"91.0\" lon=\"7.0\"/></trkseg></trk>",
    )
    path = write_gpx(tmp_path, document)
    code, stdout, stderr = run([path])
    assert code == 1
    assert "trkpt #1: error: lat-out-of-range: " in stdout


def test_missing_longitude_reports_missing_coordinate(tmp_path):
    document = gpx(
        'version="1.1" creator="t" xmlns="%s"' % GPX_11,
        "<trk><trkseg><trkpt lat=\"45.0\"/></trkseg></trk>",
    )
    path = write_gpx(tmp_path, document)
    code, stdout, stderr = run([path])
    assert code == 1
    assert "trkpt #1: error: missing-coordinate: " in stdout


def test_bad_elevation_reports_rule(tmp_path):
    document = gpx(
        'version="1.1" creator="t" xmlns="%s"' % GPX_11,
        "<trk><trkseg><trkpt lat=\"45.0\" lon=\"7.0\">"
        "<ele>high</ele></trkpt></trkseg></trk>",
    )
    path = write_gpx(tmp_path, document)
    code, stdout, stderr = run([path])
    assert code == 1
    assert "trkpt #1: error: bad-elevation: " in stdout


def test_bad_time_reports_rule(tmp_path):
    document = gpx(
        'version="1.1" creator="t" xmlns="%s"' % GPX_11,
        "<trk><trkseg><trkpt lat=\"45.0\" lon=\"7.0\">"
        "<time>2026-08-13</time></trkpt></trkseg></trk>",
    )
    path = write_gpx(tmp_path, document)
    code, stdout, stderr = run([path])
    assert code == 1
    assert "trkpt #1: error: bad-time: " in stdout


def test_full_datetime_is_accepted(tmp_path):
    document = gpx(
        'version="1.1" creator="t" xmlns="%s"' % GPX_11,
        "<trk><trkseg><trkpt lat=\"45.0\" lon=\"7.0\">"
        "<time>2026-08-13T12:00:00Z</time></trkpt></trkseg></trk>",
    )
    path = write_gpx(tmp_path, document)
    code, stdout, stderr = run([path])
    assert code == 0
    assert "bad-time" not in stdout


def test_missing_creator_reports_rule(tmp_path):
    document = gpx(
        'version="1.1" xmlns="%s"' % GPX_11,
        "<trk><trkseg><trkpt lat=\"45.0\" lon=\"7.0\"/></trkseg></trk>",
    )
    path = write_gpx(tmp_path, document)
    code, stdout, stderr = run([path])
    assert code == 1
    assert "gpx: error: missing-creator: " in stdout


def test_unexpected_version_is_warning_not_error(tmp_path):
    document = gpx(
        'version="2.0" creator="t" xmlns="%s"' % GPX_11,
        "<trk><trkseg><trkpt lat=\"45.0\" lon=\"7.0\"/></trkseg></trk>",
    )
    path = write_gpx(tmp_path, document)
    code, stdout, stderr = run([path])
    assert code == 0
    assert "gpx: warning: unexpected-version: " in stdout
    code, stdout, stderr = run(["--strict", path])
    assert code == 1
    assert "gpx: warning: unexpected-version: " in stdout


def test_empty_gpx_reports_warning(tmp_path):
    document = gpx(
        'version="1.1" creator="t" xmlns="%s"' % GPX_11,
        "",
    )
    path = write_gpx(tmp_path, document)
    code, stdout, stderr = run([path])
    assert code == 0
    assert "gpx: warning: empty-gpx: " in stdout
    code, stdout, stderr = run(["--strict", path])
    assert code == 1


def test_bad_fix_reports_rule(tmp_path):
    document = gpx(
        'version="1.1" creator="t" xmlns="%s"' % GPX_11,
        "<trk><trkseg><trkpt lat=\"45.0\" lon=\"7.0\">"
        "<fix>4d</fix></trkpt></trkseg></trk>",
    )
    path = write_gpx(tmp_path, document)
    code, stdout, stderr = run([path])
    assert code == 1
    assert "trkpt #1: error: bad-fix: " in stdout


def test_valid_fix_is_accepted(tmp_path):
    document = gpx(
        'version="1.1" creator="t" xmlns="%s"' % GPX_11,
        "<trk><trkseg><trkpt lat=\"45.0\" lon=\"7.0\">"
        "<fix>3d</fix></trkpt></trkseg></trk>",
    )
    path = write_gpx(tmp_path, document)
    code, stdout, stderr = run([path])
    assert code == 0
    assert "bad-fix" not in stdout


def test_bad_sat_reports_rule(tmp_path):
    document = gpx(
        'version="1.1" creator="t" xmlns="%s"' % GPX_11,
        "<trk><trkseg><trkpt lat=\"45.0\" lon=\"7.0\">"
        "<sat>-1</sat></trkpt></trkseg></trk>",
    )
    path = write_gpx(tmp_path, document)
    code, stdout, stderr = run([path])
    assert code == 1
    assert "trkpt #1: error: bad-sat: " in stdout


def test_valid_sat_is_accepted(tmp_path):
    document = gpx(
        'version="1.1" creator="t" xmlns="%s"' % GPX_11,
        "<trk><trkseg><trkpt lat=\"45.0\" lon=\"7.0\">"
        "<sat>7</sat></trkpt></trkseg></trk>",
    )
    path = write_gpx(tmp_path, document)
    code, stdout, stderr = run([path])
    assert code == 0
    assert "bad-sat" not in stdout


def test_malformed_xml_exits_2(tmp_path):
    path = write_gpx(tmp_path, "<gpx version=\"1.1\"")
    code, stdout, stderr = run([path])
    assert code == 2
    assert "XML does not parse" in stderr


def test_wrong_root_exits_2(tmp_path):
    path = write_gpx(tmp_path, '<?xml version="1.0"?><notes><note/></notes>')
    code, stdout, stderr = run([path])
    assert code == 2
    assert "not a gpx element" in stderr


def test_gpx10_namespace_is_accepted(tmp_path):
    document = gpx(
        'version="1.0" creator="t" xmlns="%s"' % GPX_10,
        "<trk><trkseg><trkpt lat=\"45.0\" lon=\"7.0\"/></trkseg></trk>",
    )
    path = write_gpx(tmp_path, document)
    code, stdout, stderr = run([path])
    assert code == 0
    assert "OK: GPX is valid" in stdout


def test_json_shape_and_sorting(tmp_path):
    document = gpx(
        'version="1.1" creator="maker" xmlns="%s"' % GPX_11,
        "<trk><trkseg>"
        '<trkpt lat="91.0" lon="7.0"/>'
        '<trkpt lat="45.0" lon="7.0"><time>2026-08-13</time></trkpt>'
        "</trkseg></trk>",
    )
    path = write_gpx(tmp_path, document)
    code, stdout, stderr = run(["--format", "json", path])
    assert code == 1
    document = json.loads(stdout)
    assert isinstance(document, dict)
    summary = document["summary"]
    for key in (
        "version",
        "creator",
        "waypoint_count",
        "route_count",
        "track_count",
        "track_point_count",
        "error_count",
        "warning_count",
    ):
        assert key in summary
    assert summary["version"] == "1.1"
    assert summary["creator"] == "maker"
    assert summary["track_point_count"] == 2
    assert summary["error_count"] == 2
    issues = document["issues"]
    assert [issue["location"] for issue in issues] == ["trkpt #1", "trkpt #2"]
    assert issues[0]["code"] == "lat-out-of-range"
    assert issues[1]["code"] == "bad-time"
    for issue in issues:
        for key in ("severity", "code", "location", "message"):
            assert key in issue


def test_help_lists_rules_and_exit_codes():
    code, stdout, stderr = run(["--help"])
    assert code == 0
    for rule in (
        "missing-version",
        "unexpected-version",
        "missing-creator",
        "missing-coordinate",
        "bad-coordinate",
        "lat-out-of-range",
        "lon-out-of-range",
        "bad-elevation",
        "bad-time",
        "bad-fix",
        "bad-sat",
        "empty-gpx",
    ):
        assert rule in stdout
    assert "exit codes" in stdout
    assert "0  no errors" in stdout
    assert "1  at least one error" in stdout
    assert "2  usage error" in stdout


def test_stdin_input_with_dash(tmp_path):
    document = gpx(
        'version="1.1" creator="t" xmlns="%s"' % GPX_11,
        "<trk><trkseg><trkpt lat=\"45.0\" lon=\"7.0\"/></trkseg></trk>",
    )
    code, stdout, stderr = run(["-"], stdin_bytes=document.encode("utf-8"))
    assert code == 0
    assert "OK: GPX is valid" in stdout


def test_valid_rtept_reports_no_issues_and_exits_0(tmp_path):
    document = gpx(
        'version="1.1" creator="t" xmlns="%s"' % GPX_11,
        "<rte><rtept lat=\"45.0\" lon=\"7.0\"/></rte>",
    )
    path = write_gpx(tmp_path, document)
    code, stdout, stderr = run([path])
    assert code == 0
    assert stderr == ""
    assert "OK: GPX is valid" in stdout
    assert "error:" not in stdout
    assert "warning:" not in stdout


def test_rtept_lat_out_of_range_reports_rule_and_location(tmp_path):
    document = gpx(
        'version="1.1" creator="t" xmlns="%s"' % GPX_11,
        "<rte><rtept lat=\"91.0\" lon=\"7.0\"/></rte>",
    )
    path = write_gpx(tmp_path, document)
    code, stdout, stderr = run([path])
    assert code == 1
    assert "rtept #1: error: lat-out-of-range: " in stdout


def test_location_numbering_counts_each_tag(tmp_path):
    document = gpx(
        'version="1.1" creator="t" xmlns="%s"' % GPX_11,
        "<trk><trkseg>"
        '<trkpt lat="45.0" lon="7.0"/>'
        '<trkpt lat="46.0" lon="200.0"/>'
        "</trkseg></trk>",
    )
    path = write_gpx(tmp_path, document)
    code, stdout, stderr = run([path])
    assert code == 1
    assert "trkpt #2: error: lon-out-of-range: " in stdout


def test_non_numeric_coordinate_reports_bad_coordinate(tmp_path):
    document = gpx(
        'version="1.1" creator="t" xmlns="%s"' % GPX_11,
        "<trk><trkseg><trkpt lat=\"north\" lon=\"7.0\"/></trkseg></trk>",
    )
    path = write_gpx(tmp_path, document)
    code, stdout, stderr = run([path])
    assert code == 1
    assert "trkpt #1: error: bad-coordinate: " in stdout

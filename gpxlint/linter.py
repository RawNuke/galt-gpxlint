# Author: RawNuke
# Copyright (c) 2026 RawNuke. All rights reserved.

"""The rule engine of gpxlint. It checks one parsed GPX tree."""

import datetime
import math
import re
from dataclasses import dataclass
from typing import List, Optional
from xml.etree import ElementTree

GPX_11_NS = "http://www.topografix.com/GPX/1/1"
GPX_10_NS = "http://www.topografix.com/GPX/1/0"
KNOWN_NAMESPACES = (GPX_11_NS, GPX_10_NS)
VALID_VERSIONS = ("1.0", "1.1")
VALID_FIXES = ("none", "2d", "3d", "dgps", "pps")
POINT_TAGS = ("wpt", "trkpt", "rtept")
TIME_RE = re.compile(
    r"^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(\.\d+)?(Z|[+-]\d{2}:\d{2})?$"
)


@dataclass
class Issue:
    """One finding. severity is 'error' or 'warning'."""

    severity: str
    code: str
    location: str
    message: str


@dataclass
class LintResult:
    """The outcome of one lint run."""

    issues: List[Issue]
    version: Optional[str]
    creator: Optional[str]
    waypoint_count: int
    route_count: int
    track_count: int
    track_point_count: int

    @property
    def error_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == "error")

    @property
    def warning_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == "warning")


def _is_gpx_root(root: ElementTree.Element) -> bool:
    """True when the root is a gpx element in a known GPX namespace."""
    return root.tag in ("{%s}gpx" % GPX_11_NS, "{%s}gpx" % GPX_10_NS)


def _local_name(tag: str) -> str:
    """Return the element name without the namespace."""
    return tag.rsplit("}", 1)[-1]


def _child(root: ElementTree.Element, name: str) -> Optional[ElementTree.Element]:
    """Return the first child with the given local name, or None."""
    for element in root:
        if _local_name(element.tag) == name:
            return element
    return None


def _text(element: Optional[ElementTree.Element]) -> Optional[str]:
    """Return the stripped text of an element, or None when empty."""
    if element is None or element.text is None:
        return None
    value = element.text.strip()
    return value or None


def _parse_number(text: str) -> Optional[float]:
    """Return a finite float for a decimal string, else None."""
    try:
        value = float(text)
    except ValueError:
        return None
    if not math.isfinite(value):
        return None
    return value


def _valid_datetime(text: str) -> bool:
    """True when text is a calendar-valid xsd dateTime."""
    match = TIME_RE.match(text)
    if match is None:
        return False
    year, month, day, hour, minute, second = (int(match.group(i)) for i in range(1, 7))
    timezone = match.group(8)
    try:
        datetime.date(year, month, day)
        datetime.time(hour, minute, second)
    except ValueError:
        return False
    if timezone is not None and timezone != "Z":
        offset_hour = int(timezone[1:3])
        offset_minute = int(timezone[4:6])
        if offset_hour > 14 or offset_minute > 59:
            return False
    return True


def _point_issues(point: ElementTree.Element, tag: str, index: int) -> List[Issue]:
    """Return the issues for one wpt, trkpt, or rtept."""
    issues: List[Issue] = []
    location = "%s #%d" % (tag, index)
    lat_text = point.get("lat")
    lon_text = point.get("lon")

    if lat_text is None:
        issues.append(
            Issue("error", "missing-coordinate", location,
                  "missing attribute 'lat'")
        )
    else:
        lat = _parse_number(lat_text)
        if lat is None:
            issues.append(
                Issue("error", "bad-coordinate", location,
                      "attribute 'lat' is not a number: %r" % lat_text)
            )
        elif not (-90.0 <= lat <= 90.0):
            issues.append(
                Issue("error", "lat-out-of-range", location,
                      "latitude %s out of range -90 to 90" % lat_text)
            )

    if lon_text is None:
        issues.append(
            Issue("error", "missing-coordinate", location,
                  "missing attribute 'lon'")
        )
    else:
        lon = _parse_number(lon_text)
        if lon is None:
            issues.append(
                Issue("error", "bad-coordinate", location,
                      "attribute 'lon' is not a number: %r" % lon_text)
            )
        elif not (-180.0 <= lon <= 180.0):
            issues.append(
                Issue("error", "lon-out-of-range", location,
                      "longitude %s out of range -180 to 180" % lon_text)
            )

    elevation = _text(_child(point, "ele"))
    if elevation is not None:
        if _parse_number(elevation) is None:
            issues.append(
                Issue("error", "bad-elevation", location,
                      "elevation is not a decimal number: %r" % elevation)
            )

    time_text = _text(_child(point, "time"))
    if time_text is not None and not _valid_datetime(time_text):
        issues.append(
            Issue("error", "bad-time", location,
                  "time is not a valid xsd dateTime: %r" % time_text)
        )

    fix_text = _text(_child(point, "fix"))
    if fix_text is not None and fix_text not in VALID_FIXES:
        issues.append(
            Issue("error", "bad-fix", location,
                  "fix is not one of none, 2d, 3d, dgps, pps: %r" % fix_text)
        )

    sat_text = _text(_child(point, "sat"))
    if sat_text is not None:
        try:
            sat = int(sat_text)
        except ValueError:
            sat = -1
        if sat < 0:
            issues.append(
                Issue("error", "bad-sat", location,
                      "sat is not a non-negative integer: %r" % sat_text)
            )

    return issues


def lint(root: ElementTree.Element) -> LintResult:
    """Run every rule on a parsed GPX tree and return the result.

    The caller must confirm that the root is a gpx element in a known
    GPX namespace before calling this function.
    """
    issues: List[Issue] = []
    root_issues: List[Issue] = []

    version = root.get("version")
    creator = root.get("creator")
    if version is None:
        root_issues.append(
            Issue("error", "missing-version", "gpx",
                  "gpx element has no version attribute")
        )
    elif version not in VALID_VERSIONS:
        root_issues.append(
            Issue("warning", "unexpected-version", "gpx",
                  "unexpected version %r (expected '1.0' or '1.1')" % version)
        )
    if creator is None:
        root_issues.append(
            Issue("error", "missing-creator", "gpx",
                  "gpx element has no creator attribute")
        )

    counts = {"wpt": 0, "rte": 0, "trk": 0, "trkpt": 0}
    point_indices = {"wpt": 0, "trkpt": 0, "rtept": 0}
    point_issues: List[List[Issue]] = []
    for element in root.iter():
        name = _local_name(element.tag)
        if name in counts:
            counts[name] += 1
        if name in POINT_TAGS:
            point_indices[name] += 1
            point_issues.append(_point_issues(element, name, point_indices[name]))

    if counts["wpt"] == 0 and counts["rte"] == 0 and counts["trk"] == 0:
        root_issues.append(
            Issue("warning", "empty-gpx", "gpx",
                  "gpx has no waypoint, route, or track")
        )

    # Sort issues by location order (the order in which each location
    # appears in the document), then by rule code.
    for group in point_issues:
        group.sort(key=lambda issue: issue.code)
    issues.extend(root_issues)
    for group in point_issues:
        issues.extend(group)

    return LintResult(
        issues=issues,
        version=version,
        creator=creator,
        waypoint_count=counts["wpt"],
        route_count=counts["rte"],
        track_count=counts["trk"],
        track_point_count=counts["trkpt"],
    )

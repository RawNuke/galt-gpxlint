<!--
Author: RawNuke
Copyright (c) 2026 RawNuke. All rights reserved.
-->

# gpxlint

gpxlint reads one GPX track file and reports the fields that break the
GPX 1.1 or 1.0 structure. It is a command-line tool with no third-party
dependencies. It works offline and never writes a file.

## Install

The package uses only the Python standard library.

```
python3 -m pip install .
```

You can also run it from a checkout without installing:

```
python3 -m gpxlint track.gpx
```

Run the test suite with:

```
python3 -m pytest
```

## Usage

```
python3 -m gpxlint [OPTIONS] FILE
```

FILE is a GPX XML file. Use `-` to read the file from standard input.

Options:

- `--strict`: treat warnings as errors.
- `--format text`: print one line per issue (default).
- `--format json`: print one JSON object.
- `-h`, `--help`: print the rules and the exit-code meanings.

## Example

Input:

```
python3 -m gpxlint track.gpx
```

Output:

```
trkpt #2: error: lon-out-of-range: longitude 185.6870 out of range -180 to 180
trkpt #3: error: bad-elevation: elevation is not a decimal number: '1,200'
trkpt #3: error: bad-time: time is not a valid xsd dateTime: '2026-08-13'
```

The exit code is 1.

A valid file prints:

```
OK: GPX is valid
```

The exit code is 0.

## Rules

The tool checks the gpx element and the point elements `wpt`, `trkpt`,
and `rtept`. A location names the issue site. A point location has the
form `trkpt #N`, where N is the order of that tag in the document.
A whole-file location is `gpx`.

| Code | Severity | Meaning |
| --- | --- | --- |
| missing-version | error | gpx has no version attribute |
| unexpected-version | warning | version is not '1.0' or '1.1' |
| missing-creator | error | gpx has no creator attribute |
| missing-coordinate | error | a point has no lat or no lon attribute |
| bad-coordinate | error | lat or lon is not a number |
| lat-out-of-range | error | lat is not within -90 to 90 |
| lon-out-of-range | error | lon is not within -180 to 180 |
| bad-elevation | error | the ele text is not a decimal number |
| bad-time | error | the time text is not a valid xsd dateTime |
| bad-fix | error | the fix text is not none, 2d, 3d, dgps, pps |
| bad-sat | error | the sat text is not a non-negative integer |
| empty-gpx | warning | the file has no wpt, no rte, and no trk |

## Accepted namespaces

The root element must be `gpx` in one of these namespaces:

- `http://www.topografix.com/GPX/1/1`
- `http://www.topografix.com/GPX/1/0`

Any other root element is an input error.

## Time format

A valid time is `YYYY-MM-DDThh:mm:ss` with an optional fractional
second and an optional timezone (`Z`, `+hh:mm`, or `-hh:mm`). A date
without a time is not valid. The date and time parts must be valid
calendar values.

## Exit codes

- `0`: no errors. Without `--strict`, warnings are allowed.
- `1`: at least one error, or at least one warning with `--strict`.
- `2`: usage error, unreadable file, XML that does not parse, or a
  root element that is not gpx in a GPX namespace.

## Limits

The tool checks one GPX file per run. It does not read `.gz` or `.zip`
archives. It checks structure and field values only. It does not judge
physical plausibility, GPS drift, or speed. It ignores the content of
`extensions` elements. It only reports; it never edits the file.

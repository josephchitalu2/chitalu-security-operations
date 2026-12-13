"""Read bounded JSON Lines events and produce a deterministic review-case report."""
import argparse
from collections import defaultdict
from dataclasses import asdict
from datetime import datetime, timezone
import errno
import json
import os
from pathlib import Path
import re
import stat
from typing import Iterable
from .detection import SignInEvent, detect

DEFAULT_MAX_BYTES = 16 * 1024 * 1024
DEFAULT_MAX_EVENTS = 100_000
MAX_LINE_BYTES = 64 * 1024
EVENT_TYPES = ("sign_in_failure", "sign_in_success")
_TIMESTAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)", re.ASCII)


def _json_object(fields: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in fields:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def _invalid_constant(value: str) -> None:
    raise ValueError(f"{value} is not a JSON constant")


def _timestamp(value: object) -> datetime:
    reason = "timestamp must be a valid date and time with an explicit UTC offset"
    if not isinstance(value, str) or not _TIMESTAMP.fullmatch(value):
        raise ValueError(reason)
    fmt = "%Y-%m-%dT%H:%M:%S" + (".%f" if "." in value else "") + "%z"
    try:
        return datetime.strptime(value, fmt).astimezone(timezone.utc)
    except (ValueError, OverflowError):
        raise ValueError(reason) from None


def _identifier(record: dict[str, object], key: str) -> str:
    value = record.get(key)
    if (not isinstance(value, str) or not 1 <= len(value) <= 128
            or value != value.strip() or not value.isprintable()):
        raise ValueError(f"{key} must be a nonblank, printable string of at most 128 characters")
    return value


def _event(line: str) -> SignInEvent:
    try:
        record = json.loads(line, object_pairs_hook=_json_object, parse_constant=_invalid_constant)
    except (ValueError, RecursionError):
        raise ValueError("invalid JSON or duplicate object key") from None
    if not isinstance(record, dict):
        raise ValueError("each record must be a JSON object")
    event_type = record.get("event_type")
    if not isinstance(event_type, str) or event_type not in EVENT_TYPES:
        raise ValueError("event_type must be sign_in_failure or sign_in_success")
    return SignInEvent(
        event_id=_identifier(record, "event_id"),
        timestamp=_timestamp(record.get("timestamp")),
        asset_id=_identifier(record, "asset_id"),
        account_id=_identifier(record, "account_id"),
        event_type=event_type,
    )


def load_fixture(path: Path, max_bytes: int = DEFAULT_MAX_BYTES) -> list[str]:
    """Read a bounded regular file without following symlinks or blocking on FIFOs."""
    if isinstance(max_bytes, bool) or not isinstance(max_bytes, int) or max_bytes < 1:
        raise ValueError("max_bytes must be a positive integer")
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(Path(path), flags)
    except OSError as error:
        if error.errno == errno.ELOOP:
            raise ValueError("Symbolic links are not accepted") from None
        raise
    try:
        before = os.fstat(descriptor)
        if not stat.S_ISREG(before.st_mode):
            raise ValueError("Input must be a regular file")
        if before.st_size > max_bytes:
            raise ValueError("Fixture exceeds byte limit")
        chunks, total = [], 0
        while total <= max_bytes:
            chunk = os.read(descriptor, min(1024 * 1024, max_bytes + 1 - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
        after = os.fstat(descriptor)
        identity_before = (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
        identity_after = (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns)
        if total > max_bytes:
            raise ValueError("Fixture exceeds byte limit while reading")
        if identity_before != identity_after or total != before.st_size:
            raise ValueError("Fixture changed while it was being read")
        try:
            return b"".join(chunks).decode("utf-8").splitlines()
        except UnicodeDecodeError:
            raise ValueError("Fixture must be valid UTF-8") from None
    finally:
        os.close(descriptor)


def replay(lines: Iterable[str], *, max_events: int = DEFAULT_MAX_EVENTS,
           max_line_bytes: int = MAX_LINE_BYTES) -> dict[str, object]:
    """Replay validated events with hard limits on record count and record size."""
    if isinstance(max_events, bool) or not isinstance(max_events, int) or max_events < 1:
        raise ValueError("max_events must be a positive integer")
    if isinstance(max_line_bytes, bool) or not isinstance(max_line_bytes, int) or max_line_bytes < 1:
        raise ValueError("max_line_bytes must be a positive integer")
    candidates: dict[str, list[tuple[int, SignInEvent]]] = defaultdict(list)
    rejected: list[tuple[int, str]] = []
    records_seen = 0
    for line_no, line in enumerate(lines, 1):
        if not line.strip():
            continue
        records_seen += 1
        if records_seen > max_events:
            raise ValueError(f"Fixture exceeds the {max_events} record limit")
        if len(line.encode("utf-8")) > max_line_bytes:
            rejected.append((line_no, "record exceeds the per-line byte limit"))
            continue
        try:
            event = _event(line)
        except ValueError as error:
            rejected.append((line_no, str(error)))
        else:
            candidates[event.event_id].append((line_no, event))
    accepted, duplicates = [], 0
    for records in candidates.values():
        first = records[0][1]
        if any(event != first for _, event in records):
            rejected.extend((line, "event_id identifies conflicting records") for line, _ in records)
        else:
            accepted.append(first)
            duplicates += len(records) - 1
    return {
        "accepted_events": len(accepted),
        "duplicate_events": duplicates,
        "rejected_records": [{"line": line, "reason": reason} for line, reason in sorted(rejected)],
        "cases": [{**asdict(case), "event_ids": list(case.event_ids)} for case in detect(accepted)],
    }


def write_report(path: Path, report: dict[str, object]) -> None:
    """Create a private JSON report; refuse to overwrite an existing path."""
    descriptor = os.open(Path(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_CLOEXEC", 0), 0o600)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
            descriptor = -1
            json.dump(report, stream, indent=2, ensure_ascii=True)
            stream.write("\n")
    finally:
        if descriptor >= 0:
            os.close(descriptor)


def main() -> int:
    parser = argparse.ArgumentParser(description="Replay bounded synthetic sign-in JSONL and print review cases.")
    parser.add_argument("input", type=Path, help="UTF-8 JSON Lines fixture")
    parser.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES, help="Maximum fixture size (default 16 MiB)")
    parser.add_argument("--max-events", type=int, default=DEFAULT_MAX_EVENTS, help="Maximum nonblank records (default 100000)")
    parser.add_argument("--output", type=Path, help="Create a new JSON report with owner-only permissions; never overwrite")
    args = parser.parse_args()
    try:
        lines = load_fixture(args.input, args.max_bytes)
        report = replay(lines, max_events=args.max_events)
        if args.output:
            write_report(args.output, report)
        else:
            print(json.dumps(report, indent=2, ensure_ascii=True))
    except OSError as error:
        parser.exit(2, "Could not read fixture: " + ascii(str(error)) + "\n")
    except ValueError as error:
        parser.exit(2, "Replay failed: " + ascii(str(error)) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

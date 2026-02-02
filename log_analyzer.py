from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional, Iterator, List, Dict, Tuple
import argparse
import json

# ============================================================
# Constants
# ============================================================

VALID_LEVELS = {"INFO", "WARN", "ERROR"}

# ============================================================
# Data Model
# ============================================================

@dataclass
class LogEntry:
    timestamp: datetime
    level: str
    message: str

# ============================================================
# Input & Preprocessing
# ============================================================

def read_log_file(file_path: Path) -> Iterator[str]:
    with open(file_path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            yield line.rstrip("\n")

def preprocess_line(line: str) -> Optional[str]:
    stripped = line.strip()
    return stripped if stripped else None

# ============================================================
# Parsing & Validation
# ============================================================

def split_fields(line: str):
    # Split only on the first two pipes; allow pipes inside message
    parts = [p.strip() for p in line.split("|", 2)]
    if len(parts) != 3:
        return None
    return parts

def parse_timestamp(ts: str) -> Optional[datetime]:
    try:
        if ts.endswith("Z"):
            ts = ts[:-1]
        return datetime.fromisoformat(ts)
    except ValueError:
        return None

def validate_log_level(level: str) -> Optional[str]:
    return level if level in VALID_LEVELS else None

def parse_log_line(line: str) -> Optional[LogEntry]:
    preprocessed = preprocess_line(line)
    if not preprocessed:
        return None

    fields = split_fields(preprocessed)
    if not fields:
        return None

    ts_raw, level_raw, message = fields
    ts = parse_timestamp(ts_raw)
    level = validate_log_level(level_raw)

    if not ts or not level:
        return None

    return LogEntry(timestamp=ts, level=level, message=message)

# ============================================================
# Filtering
# ============================================================

def filter_by_level(logs: List[LogEntry], level: str) -> List[LogEntry]:
    return [log for log in logs if log.level == level]

def filter_by_time_range(
    logs: List[LogEntry],
    start: Optional[datetime],
    end: Optional[datetime],
) -> List[LogEntry]:
    result: List[LogEntry] = []
    for log in logs:
        if start and log.timestamp < start:
            continue
        if end and log.timestamp > end:
            continue
        result.append(log)
    return result

# ============================================================
# Analyses
# ============================================================

def analyze_statistics(logs: List[LogEntry]) -> Dict:
    counts = {level: 0 for level in VALID_LEVELS}
    for log in logs:
        counts[log.level] += 1

    return {
        "total_logs": len(logs),
        "by_level": counts,
    }

def analyze_error_patterns(logs: List[LogEntry]) -> Dict:
    error_logs = filter_by_level(logs, "ERROR")
    error_counts: Dict[str, int] = {}

    for log in error_logs:
        error_counts[log.message] = error_counts.get(log.message, 0) + 1

    top_errors = sorted(
        error_counts.items(),
        key=lambda x: x[1],
        reverse=True,
    )[:3]

    return {
        "top_errors": top_errors,
    }

def analyze_error_timeline(logs: List[LogEntry]) -> Dict[str, int]:
    timeline: Dict[str, int] = {}
    for log in filter_by_level(logs, "ERROR"):
        bucket = log.timestamp.strftime("%Y-%m-%d %H:%M")
        timeline[bucket] = timeline.get(bucket, 0) + 1
    return timeline

# ============================================================
# Output Helpers
# ============================================================

def format_log_entry(log: LogEntry) -> str:
    return f"{log.timestamp.isoformat()} | {log.level} | {log.message}"

def print_logs(logs: List[LogEntry]):
    print("\n--- Logs ---")
    if not logs:
        print("No logs matched the given filters.")
        return
    for log in logs:
        print(format_log_entry(log))

def print_statistics(stats: Dict):
    print("\n--- Statistics ---")
    print(f"Total logs: {stats['total_logs']}")
    for level, count in stats["by_level"].items():
        print(f"{level}: {count}")

def print_top_errors(errors: Dict):
    print("\n--- Top Errors ---")
    if errors["top_errors"]:
        for i, (msg, count) in enumerate(errors["top_errors"], start=1):
            print(f"{i}. ({count}) {msg}")
    else:
        print("No ERROR logs found.")

def print_error_timeline(timeline: Dict[str, int]):
    print("\n--- Errors Per Minute ---")
    if timeline:
        for minute, count in sorted(timeline.items()):
            print(f"{minute} -> {count}")
    else:
        print("No ERROR logs found.")

# ============================================================
# CLI
# ============================================================

def parse_datetime_arg(value: str) -> datetime:
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"Invalid datetime: {value}")

def main():
    parser = argparse.ArgumentParser(description="Log Analyzer (Task B)")
    parser.add_argument("file")
    parser.add_argument("--level", choices=sorted(VALID_LEVELS))
    parser.add_argument("--start", type=parse_datetime_arg)
    parser.add_argument("--end", type=parse_datetime_arg)
    parser.add_argument("--stats", action="store_true")
    parser.add_argument("--errors", action="store_true")
    parser.add_argument("--timeline", action="store_true")
    parser.add_argument("--show-logs", action="store_true",
                        help="Show all logs after applying filters")
    parser.add_argument("--json", action="store_true")

    args = parser.parse_args()

    log_file = Path(args.file)
    if not log_file.is_file():
        print(f"Error: File '{args.file}' does not exist.")
        return

    logs: List[LogEntry] = []
    for line in read_log_file(log_file):
        entry = parse_log_line(line)
        if entry:
            logs.append(entry)

    if args.level:
        logs = filter_by_level(logs, args.level)
        args.show_logs = True # If level filter is applied, show logs by default

    if args.start or args.end:
        logs = filter_by_time_range(logs, args.start, args.end)

    if args.show_logs:
        if args.json:
            print(json.dumps(
                {
                    "logs": [
                        {
                            "timestamp": log.timestamp.isoformat(),
                            "level": log.level,
                            "message": log.message,
                        }
                        for log in logs
                    ]
                },
                indent=2,
            ))
        else:
            print_logs(logs)
        return

    output: Dict = {}

    if args.stats:
        output["statistics"] = analyze_statistics(logs)
    if args.errors:
        output["error_analysis"] = analyze_error_patterns(logs)
    if args.timeline:
        output["error_timeline"] = analyze_error_timeline(logs)

    if not (args.stats or args.errors or args.timeline):
        output["statistics"] = analyze_statistics(logs)
        output["error_analysis"] = analyze_error_patterns(logs)
        output["error_timeline"] = analyze_error_timeline(logs)

    if args.json:
        print(json.dumps(output, indent=2))
    else:
        if "statistics" in output:
            print_statistics(output["statistics"])
        if "error_analysis" in output:
            print_top_errors(output["error_analysis"])
        if "error_timeline" in output:
            print_error_timeline(output["error_timeline"])

if __name__ == "__main__":
    main()

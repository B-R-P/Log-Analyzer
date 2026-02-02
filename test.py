import unittest
import tempfile
import os
import json
from pathlib import Path
from datetime import datetime
import log_analyzer as la

# ============================================================
# Helper Utilities
# ============================================================

def make_log(ts, level, msg="x"):
    """
    Create a LogEntry instance for testing purposes.
    """
    return la.LogEntry(ts, level, msg)


def write_temp_log(content: str) -> str:
    """
    Write log content to a temporary file.
    """
    f = tempfile.NamedTemporaryFile(mode="w", delete=False)
    f.write(content)
    f.close()
    return f.name


# ============================================================
# Parsing & Validation Tests
# ============================================================

class TestParsing(unittest.TestCase):
    """
    Tests for parsing and validating individual log lines.
    """

    def test_valid_log_is_parsed(self):
        """
        A correctly formatted log line should produce a LogEntry.
        """
        entry = la.parse_log_line("2026-01-01T10:00:00Z | ERROR | failure")
        self.assertIsNotNone(entry)
        self.assertEqual(entry.level, "ERROR")

    def test_invalid_structure_is_rejected(self):
        """
        Log lines with invalid structure should be rejected safely.
        """
        for line in ["bad", "a|b", "2026 | INFO | msg"]:
            self.assertIsNone(la.parse_log_line(line))

    def test_invalid_timestamp_is_rejected(self):
        """
        Log lines with invalid timestamps should not be parsed.
        """
        line = "2026-99-99T99:99:99Z | ERROR | bad"
        self.assertIsNone(la.parse_log_line(line))

    def test_case_sensitive_log_levels(self):
        """
        Log levels must be uppercase; lowercase values are invalid.
        """
        line = "2026-01-01T10:00:00Z | error | bad"
        self.assertIsNone(la.parse_log_line(line))


# ============================================================
# Filtering Tests
# ============================================================

class TestFiltering(unittest.TestCase):
    """
    Tests for filtering logs by level and time range.
    """

    def setUp(self):
        self.logs = [
            make_log(datetime(2026, 1, 1, 10, 0), "INFO"),
            make_log(datetime(2026, 1, 1, 10, 1), "ERROR"),
            make_log(datetime(2026, 1, 1, 10, 2), "ERROR"),
        ]

    def test_filter_by_level(self):
        """
        Filtering by log level should return only matching entries.
        """
        errors = la.filter_by_level(self.logs, "ERROR")
        self.assertEqual(len(errors), 2)

    def test_filter_by_time_range(self):
        """
        Filtering by start time should include logs at or after that time.
        """
        start = datetime(2026, 1, 1, 10, 1)
        result = la.filter_by_time_range(self.logs, start, None)
        self.assertEqual(len(result), 2)


# ============================================================
# Statistics Analysis Tests
# ============================================================

class TestStatisticsAnalysis(unittest.TestCase):
    """
    Tests for statistical aggregation of logs.
    """

    def test_statistics_counts(self):
        """
        Total log count and per-level counts should be correct.
        """
        logs = [
            make_log(datetime.now(), "INFO"),
            make_log(datetime.now(), "ERROR"),
        ]

        stats = la.analyze_statistics(logs)
        self.assertEqual(stats["total_logs"], 2)
        self.assertEqual(stats["by_level"]["ERROR"], 1)


# ============================================================
# Error Pattern Analysis Tests
# ============================================================

class TestErrorAnalysis(unittest.TestCase):
    """
    Tests for error message aggregation and top-N selection.
    """

    def test_top_errors_limited_to_three(self):
        """
        Only the top three most frequent error messages should be returned.
        """
        logs = [
            make_log(datetime.now(), "ERROR", "E1"),
            make_log(datetime.now(), "ERROR", "E2"),
            make_log(datetime.now(), "ERROR", "E3"),
            make_log(datetime.now(), "ERROR", "E4"),
        ]

        result = la.analyze_error_patterns(logs)
        self.assertEqual(len(result["top_errors"]), 3)

    def test_non_error_logs_ignored(self):
        """
        Non-ERROR log entries must not appear in error analysis results.
        """
        logs = [
            make_log(datetime.now(), "ERROR", "E1"),
            make_log(datetime.now(), "INFO", "I1"),
        ]

        result = la.analyze_error_patterns(logs)
        self.assertEqual(result["top_errors"][0][0], "E1")


# ============================================================
# Time-Based Error Analysis Tests
# ============================================================

class TestErrorTimeline(unittest.TestCase):
    """
    Tests for error aggregation by minute.
    """

    def test_errors_grouped_by_minute(self):
        """
        Errors within the same minute should be grouped together.
        """
        logs = [
            make_log(datetime(2026, 1, 1, 10, 5, 1), "ERROR"),
            make_log(datetime(2026, 1, 1, 10, 5, 59), "ERROR"),
        ]

        timeline = la.analyze_error_timeline(logs)
        self.assertEqual(list(timeline.values())[0], 2)

    def test_no_errors_returns_empty(self):
        """
        If there are no ERROR logs, the timeline should be empty.
        """
        self.assertEqual(la.analyze_error_timeline([]), {})


# ============================================================
# End-to-End File Handling Tests
# ============================================================

class TestEndToEnd(unittest.TestCase):
    """
    End-to-end tests using actual files to validate robustness.
    """

    def test_empty_file(self):
        """
        An empty log file should produce zero valid entries.
        """
        path = write_temp_log("")
        try:
            logs = []
            for line in la.read_log_file(Path(path)):
                entry = la.parse_log_line(line)
                if entry:
                    logs.append(entry)

            stats = la.analyze_statistics(logs)
            self.assertEqual(stats["total_logs"], 0)
        finally:
            os.remove(path)

    def test_invalid_lines_only(self):
        """
        A file containing only invalid lines should be handled gracefully.
        """
        path = write_temp_log("bad\nwrong\n")
        try:
            logs = []
            for line in la.read_log_file(Path(path)):
                entry = la.parse_log_line(line)
                if entry:
                    logs.append(entry)

            stats = la.analyze_statistics(logs)
            self.assertEqual(stats["total_logs"], 0)
        finally:
            os.remove(path)


# ============================================================
# JSON Serialization Tests
# ============================================================

class TestJsonSerialization(unittest.TestCase):
    """
    Tests ensuring analysis outputs are JSON-serializable.
    """

    def test_outputs_are_json_serializable(self):
        """
        All analysis outputs should be safely serializable to JSON.
        """
        logs = [make_log(datetime.now(), "ERROR", "E1")]

        data = {
            "statistics": la.analyze_statistics(logs),
            "error_analysis": la.analyze_error_patterns(logs),
            "timeline": la.analyze_error_timeline(logs),
        }

        json.dumps(data, default=str)


if __name__ == "__main__":
    unittest.main()

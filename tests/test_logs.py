from pathlib import Path

LOG_FILE = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "sample_logs.txt"

def test_log_file_exists():
    assert LOG_FILE.exists(), "logs/sample.log is missing"

def test_log_has_entries():
    lines = [line for line in LOG_FILE.read_text().splitlines() if line.strip()]
    assert len(lines) >= 10, "Sample log should contain at least 10 entries"

def test_each_line_has_six_fields():
    lines = [line for line in LOG_FILE.read_text().splitlines() if line.strip()]
    for line in lines:
        assert line.count("|") >= 5, f"Bad log line: {line}"

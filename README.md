
# Task B — Log Analyzer

## Overview
**Task B: Log Analyzer** is a command-line tool that parses application logs and produces focused, meaningful insights.  
The solution emphasizes **clean parsing**, **defensive handling of malformed input**, and **clear separation of outputs for each feature**.

This project was implemented as part of **Round 2 – Machine Coding Task** for Incredible Visibility Solutions.


## Log Format Assumption

Each log entry is expected to be on a single line in the following format:

```

<timestamp> | <level> | <message>

```

Example:
```

2026-01-21T10:05:12Z | ERROR | Database connection failed
2026-01-21T10:05:15Z | INFO  | Retry attempt started

```

- **timestamp**: ISO-8601 format (`Z` suffix supported)
- **level**: `INFO`, `WARN`, or `ERROR`
- **message**: Free-text message

Malformed, empty, or invalid lines are **safely ignored** without terminating execution.


## Features Implemented

### 1. Log Parsing
- Reads log files line by line (memory efficient)
- Trims whitespace and validates structure
- Validates timestamps and log levels
- Skips malformed or invalid entries gracefully


### 2. Statistics
Produces statistics **after applying filters (if any)**:
- Total number of valid log entries
- Count of logs per level (`INFO`, `WARN`, `ERROR`)



### 3. Error Analysis
- Identifies the **top 3 most frequent ERROR messages**
- Frequency is calculated using exact message matching
- Considers only logs with level `ERROR`


### 4. Time-Based Analysis
- Aggregates `ERROR` logs into **minute-level time buckets**
- Reports number of errors per minute

### 5. Filtering
- Filter logs by:
  - Log level
  - Start timestamp
  - End timestamp
- Filters can be combined
- All analyses operate **only on the filtered dataset**


### 6. Show Filtered Logs
- Displays all log entries **after filters are applied**


### 7. Output Modes
- Human-readable console output (default)
- Structured JSON output (via `--json` flag)


## Project Structure

```

log_analyzer.py   # Main CLI application
test.py           # Unit tests
README.md         # Project documentation
logs.txt          # Sample log file

````


## Requirements
- Python 3
- No external dependencies 

## How to Run

### Basic Usage
Runs all analyses (statistics, error analysis, and timeline):

```bash
python log_analyzer.py <log_file>
````


### Optional Flags

| Flag                     | Description                       |
| ------------------------ | --------------------------------- |
| `--level INFO\|WARN\|ERROR` | Filter logs by level        |
| `--start <ISO_DATETIME>` | Filter logs from this timestamp   |
| `--end <ISO_DATETIME>`   | Filter logs up to this timestamp  |
| `--stats`                | Show only statistics              |
| `--errors`               | Show only top error messages      |
| `--timeline`             | Show only error timeline          |
| `--show-logs`            | Show all logs                     |
| `--json`                 | Output results as structured JSON |


### Examples

Show statistics only:

```bash
python log_analyzer.py logs.txt --stats
```

Filter ERROR logs and show timeline:

```bash
python log_analyzer.py logs.txt --level ERROR --timeline
```

Show filtered logs within a time range:

```bash
python log_analyzer.py logs.txt \
  --start 2026-01-21T10:00 \
  --end 2026-01-21T10:30 \
  --show-logs
```

Output JSON:

```bash
python log_analyzer.py logs.txt --errors --json
```


## Testing

Run unit tests using:

```bash
python test.py
```


## Design Decisions

* **Dataclass-based model** for clear, typed log representation
* **Pure functions** for parsing, filtering, and analysis to improve testability
* **Defensive parsing** to handle real-world, imperfect log files
* **Explicit feature separation** to keep outputs focused and predictable
* **CLI-first design** for clarity and ease of use
* **Standard library only** for portability and simplicity


## Assumptions

* Log levels are limited to `INFO`, `WARN`, and `ERROR`
* Timestamps follow ISO-8601 format
* Error frequency is based on exact message matching


## AI Usage Disclosure

* **AI tools used**: ChatGPT, GitHub Copilot
* **Used for**:
  * Clarifying task requirements
  * Identifying all edge cases
  * Designing and generating code
  * Improving code quality
  * Creating unit tests
  * Test input generation
  * Documentation

* **Manually verified**:
  * Parsing logic
  * Filtering behaviour
  * Unit tests
  * CLI arguments
  * Output correctness

All AI-assisted suggestions were reviewed, adapted, and validated manually.
# Usage Guide

## Install

    git clone https://github.com/Chenthurr/pydebugger.git
    cd pydebugger
    python -m venv .venv

Activate the environment, then install the package:

    # Windows PowerShell
    .venv\Scripts\Activate.ps1

    # macOS / Linux
    source .venv/bin/activate

    python -m pip install --upgrade pip
    pip install -e ".[dev]"

The installation creates the debugtool command.

## Run one script

    debugtool run path/to/script.py
    debugtool run --timeout 15 path/to/script.py

The timeout is per script and defaults to 60 seconds. A timed-out script is recorded with a TimeoutError and exit code 124. If the selected Python interpreter cannot be started, the failed launch is recorded with exit code 127.

## Run a directory

    debugtool run --all sample_scripts/
    debugtool run --all --recursive sample_scripts/

The recursive option includes Python files in nested directories. Use this only on scripts you intend to execute: pydebugger runs them with your current operating-system permissions and is not a sandbox.

## View reports

    debugtool report
    debugtool tail
    debugtool tail --limit 50
    debugtool tail --live
    debugtool history bug_type_error.py

- report shows totals, categories, and the most frequent error signatures.
- tail shows recent failed runs; successful runs are excluded from the error feed.
- history shows the latest runs for the requested script name.

## Export records

    debugtool export exports/runs.jsonl

The export creates missing parent directories and writes one JSON object per line.

## Choose a database

Every command accepts --db:

    debugtool run script.py --db ./.pydebugger/runs.db
    debugtool report --db ./.pydebugger/runs.db
    debugtool export exports/runs.jsonl --db ./.pydebugger/runs.db

By default, records are stored in ~/.pydebugger/runs.db.

## Troubleshooting

- If debugtool is not found, activate the virtual environment and reinstall with pip install -e .
- If a run times out, increase --timeout or investigate why the target script is taking too long.
- If a script requires a particular working directory or environment variables, launch pydebugger from that environment.
- Do not run untrusted scripts unless you have isolated them with an external sandbox.

## Development checks

    pytest
    ruff check pydebugger tests benchmark
    mypy pydebugger

CI runs these checks on Python 3.9 through 3.14.

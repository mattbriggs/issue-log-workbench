# Quick Start

Get Issue Log Workbench running on your machine in under 5 minutes.

## Prerequisites

- Python 3.11 or newer (`python --version`)
- pip (bundled with Python)
- A terminal / command prompt

## Step-by-Step

### 1. Clone the repository

```bash
git clone https://github.com/your-org/issue-log-workbench.git
cd issue-log-workbench
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it:

=== "macOS / Linux"

    ```bash
    source .venv/bin/activate
    ```

=== "Windows (Command Prompt)"

    ```bat
    .venv\Scripts\activate.bat
    ```

=== "Windows (PowerShell)"

    ```powershell
    .venv\Scripts\Activate.ps1
    ```

### 3. Install the package

```bash
pip install -e ".[dev]"
```

This installs the workbench in editable mode along with all development dependencies (pytest, ruff, mkdocs, etc.).

### 4. Initialise the database

```bash
workbench init-db
```

This creates `~/.issue_workbench/workbench.db` and `~/.issue_workbench/attachments/`.

### 5. Start the server

```bash
workbench serve
```

You should see output like:

```
Starting Issue Log Workbench on http://127.0.0.1:8000
INFO:     Uvicorn running on http://127.0.0.1:8000
```

### 6. Open the app

Open **http://127.0.0.1:8000** in your browser. You will see the empty issue list.

## Common CLI Options

```bash
workbench serve --port 9000          # use a different port
workbench serve --reload             # auto-reload on code changes
workbench serve --host 0.0.0.0       # listen on all interfaces (caution!)
workbench init-db                    # re-run to apply schema changes
```

## Configuration via Environment Variables

All settings can be overridden with `WORKBENCH_*` environment variables or a `.env` file in the project root:

```dotenv
WORKBENCH_PORT=9000
WORKBENCH_DEBUG=true
WORKBENCH_DATA_DIR=/tmp/my_workbench
```

## Next Steps

- [Import a spreadsheet](importing.md) to populate the database
- [Export issues](exporting.md) as CSV, XLSX, or Markdown

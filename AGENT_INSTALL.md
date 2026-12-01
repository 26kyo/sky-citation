# Agent Installation Guide (`AGENT_INSTALL.md`)

> Instructions for AI coding agents (Antigravity, Claude Code, Codex, Cursor, Windsurf, etc.) to install and verify the `sky-citation` skill automatically on behalf of the user.

## Step 1: Locate Your Agent's Skills Directory

Detect the active agent environment and pick the matching skills root (ask the user only if ambiguous):

| Agent / Tool | Typical Global Skills Directory |
| :--- | :--- |
| Antigravity | `~/.gemini/config/skills/` |
| Claude Code | `~/.claude/skills/` |
| Codex | `~/.codex/skills/` |
| Cursor | `~/.cursor/skills/` |
| Project-local (any agent) | `<project>/.agents/skills/` or `<project>/.claude/skills/` |

Target directory for this skill: `<SKILLS_DIR>/sky-citation`.

## Step 2: Fetch & Copy the `sky-citation/` Folder

Clone or download this repository into a temporary folder and copy `sky-citation/` into `<SKILLS_DIR>/sky-citation`:

```bash
git clone --depth 1 https://github.com/26kyo/sky-citation.git /tmp/sky-citation-install
mkdir -p "<SKILLS_DIR>"
cp -r /tmp/sky-citation-install/sky-citation "<SKILLS_DIR>/sky-citation"
rm -rf /tmp/sky-citation-install
```

*(On Windows PowerShell, use `Copy-Item -Recurse` into the user's home skills path.)*

If `<SKILLS_DIR>/sky-citation` already exists, confirm with the user before overwriting.

## Step 3: Set Up the Python Runtime

`verify` and `format` require **Python 3.9+ standard library only** (zero extra installation).

To also enable Word `.docx` auditing (`audit-docx`, which uses `python-docx`):

1. Check if `uv` is available (`uv --version`):
   - **If `uv` is installed**: no virtual environment is needed! `sky_cite.py` declares PEP 723 inline dependencies and runs directly via `uv run`.
   - **If `uv` is NOT installed**: create a self-contained venv inside the skill folder:
     ```bash
     python3 -m venv "<SKILLS_DIR>/sky-citation/.venv"
     "<SKILLS_DIR>/sky-citation/.venv/bin/pip" install -r "<SKILLS_DIR>/sky-citation/requirements.txt"
     ```
     *(Windows: `"<SKILLS_DIR>\sky-citation\.venv\Scripts\pip.exe" install -r "<SKILLS_DIR>\sky-citation\requirements.txt"`)*

## Step 4: Run Environment Self-Check

Verify the CLI runs with Python standard library:

```bash
python3 "<SKILLS_DIR>/sky-citation/scripts/sky_cite.py" --help
```

Optionally verify `python-docx` for `audit-docx`:

```bash
uv run "<SKILLS_DIR>/sky-citation/scripts/sky_cite.py" audit-docx --help
# or without uv:
"<SKILLS_DIR>/sky-citation/.venv/bin/python" -c "import docx; print('python-docx ready')"
```

## Step 5: Report Completion

Confirm to the user:
1. Where the skill was installed (`<SKILLS_DIR>/sky-citation`).
2. Which runtime mode is active (`uv run`, `.venv`, or stdlib-only for `verify`/`format`).

# Setup on Windows (terminal + VS Code)

You type each line in the VS Code terminal (Terminal > New Terminal, which opens PowerShell).
Lines starting with `#` are explanations; don't type those.

## 1. Get this branch

You already have the repo at `C:\Users\charl\OneDrive\Documents\GitHub\pm-agent-rag`.

```
cd C:\Users\charl\OneDrive\Documents\GitHub\pm-agent-rag
git fetch origin
git checkout claude/project-thread-qp6x5z
code .
```
(`code .` opens the folder in VS Code. If you don't have the repo yet: `git clone https://github.com/charlesbeyer05/pm-agent-rag.git` first.)

## 2. Make a private Python box for this project (once)

A "virtual environment" (venv) is a folder, `.venv`, holding this project's own copy of Python packages,
so nothing clashes with other projects. You need Python 3.11 or newer (`python --version`).

```
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
- After activating, the prompt starts with `(.venv)`. Do the activate line every time you open a new terminal
  (VS Code usually does it for you once the interpreter is picked, step 4).
- If PowerShell says "running scripts is disabled", run this once, then activate again:
  `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

## 3. Your settings file (.env)

```
copy .env.example .env
```
Open `.env` in VS Code and set:
- `LIBRARY_ROOT=C:\Users\charl\Downloads\full_research_library` (the folder holding "Interviews split 2026-12-06").
- `ANTHROPIC_API_KEY=` leave blank for now. Search doesn't need it. When the agent is built, either run
  `ant auth login` (browser sign-in, no key to copy) or paste a key from the Claude Console here.

`.env` is in `.gitignore`, so the key never goes to GitHub.

## 4. Point VS Code at the venv (once)

Ctrl+Shift+P > "Python: Select Interpreter" > pick the one showing `.venv`. Install the Python extension if asked.

## 5. Run things

From the terminal:
```
python pipeline/chunk.py chunks_all34.json                           # cut 34 interviews into 866 chunks
python pipeline/ask.py chunks_all34.json "When should you sell?"     # keyword search, no key needed
python agent/run.py --check "When should you sell?"                  # agent health check
```
Or press F5 (Run and Debug panel): the three entries in `.vscode/launch.json` do the same with one click,
and you can set breakpoints to watch the code step by step.

## Notes
- The repo lives in OneDrive. If OneDrive syncing `.venv` gets slow, right-click `.venv` > "Free up space"
  is not enough; better to pause sync or move the repo to `C:\Users\charl\code\`.
- Local Claude Code in the same folder can edit any of this; the files explain themselves at the top.

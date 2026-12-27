# AGENTS.md

- `dirsnap.py` is one file with no third-party runtime dependency. Keep it that way.
- It must behave the same on Linux and Windows, including when it is called from Git Bash.
- Tests: `python -m pytest -q` and `bash tests/smoke.sh`. CI runs both on `ubuntu-latest` and `windows-latest`; a change is done when both jobs pass.
- Do not skip a test on one platform to make CI pass. If the platforms really differ, define the behavior in the README and test it on each.

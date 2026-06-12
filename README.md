# Scripts

A collection of local utility scripts, desktop environment tweaks, and automation tools.

## Structure

- `desktop/`: Hardware configurations and desktop environment wrappers.
- `dev/`: Development utilities and code analysis tools (including `hx-find`, `hx-jump`, and `git-scan`).
- `multimedia/`: Audio and video download/extraction tools.
- `services/`: Background monitors and systemd service files.
- `tests/`: Automated test suites (using pytest).
- `utils/`: Generic command-line utility scripts.

## Prerequisites

### System packages

```bash
sudo apt install ripgrep fzf xinput
```

- `ripgrep` (`rg`): For fast code searching.
- `fzf`: For fuzzy selection in the CLI.
- `xinput`: For touchpad toggle support.

### uv

Python package manager used to create and sync the virtual environment:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### gitleaks

Used by `git-scan` to detect leaked secrets across the full git history.
Download the static binary and place it on your `PATH` (e.g. `~/.local/bin`):

```bash
curl -sSL https://github.com/gitleaks/gitleaks/releases/latest/download/gitleaks_<version>_linux_x64.tar.gz \
  | tar -xz -C /tmp gitleaks
mv /tmp/gitleaks ~/.local/bin/
```

Check the latest version number at https://github.com/gitleaks/gitleaks/releases.

## Installation

This repository uses a centralized installer that deploys virtual environment-isolated
binary wrappers straight to your local path (`~/.local/bin`):

```bash
# 1. Create and sync the virtual environment
uv sync
# 2. Deploy the shims
./setup.py
```

## Usage: Developer Bridge

The `dev/` tools allow seamless navigation from your terminal directly into a running `hx` instance within `tmux`:

- `hx-find <pattern>`: Search code using `ripgrep` and `fzf`, then jump to the selected result in Helix.
- `hx-jump <file:line>`: Directly command a `tmux` pane running Helix to open a specific file and line.

## Usage: Security

### git-scan

Scans a git repository's full history and working tree for leaked secrets
and credentials before making it public, using `gitleaks`:

```bash
git-scan [path-to-repo]
```

Defaults to the current directory if no path is given.

## Usage: Desktop Tools

### Touchpad toggle

Two shims are deployed to `~/.local/bin`:

- `toggle-touchpad`: Toggles the touchpad on/off via `xinput`.
- `toggle-touchpad-click`: Wrapper that enforces `DISPLAY=:0` before calling
  `toggle-touchpad`. Use this one for desktop shortcuts, which launch outside
  the X session and would otherwise fail silently.
  To bind it to a key in MATE:
  **System → Preferences → Keyboard → Shortcuts → Add**
  Command: `toggle-touchpad-click`

## Testing

To run the test suite inside the local environment:

```bash
uv run pytest tests/
```

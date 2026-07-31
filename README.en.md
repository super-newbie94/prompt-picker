# Prompt Picker

English | [简体中文](README.md)

[![Tests](https://github.com/super-newbie94/prompt-picker/actions/workflows/tests.yml/badge.svg)](https://github.com/super-newbie94/prompt-picker/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/)

A lightweight terminal prompt manager for macOS. Prompt Picker uses `fzf` to
search a local Markdown prompt library, prints the selected prompt to the
terminal, and copies it to the clipboard.

When adding a prompt, it can ask DeepSeek to extract only the title, tags, and
description. The prompt body is never rewritten.

## Quick start

Install the dependency and Prompt Picker:

```bash
brew install fzf
uv tool install git+https://github.com/super-newbie94/prompt-picker.git
```

Open the complete help:

```bash
prompt help
```

Search:

```bash
prompt
prompt code review
```

Copy one complete prompt, then add it to the library:

```bash
prompt add
```

`prompt add` requires a DeepSeek API key. See
[Configure the DeepSeek API key](#configure-the-deepseek-api-key).

## Features

- Fuzzy-search titles, tags, descriptions, and prompt bodies.
- Select and preview prompts in the terminal.
- Print and copy the selected body with one key press.
- Store every prompt as an editable Markdown file.
- Import one complete prompt from the clipboard or standard input.
- Extract metadata with DeepSeek while preserving the original body.
- Diagnose the local environment and display built-in command help.

## Requirements

- macOS
- Python 3.11 or newer
- [`fzf`](https://github.com/junegunn/fzf)
- [`uv`](https://docs.astral.sh/uv/) (recommended)

Install `fzf`:

```bash
brew install fzf
```

If necessary, follow the
[`uv` installation guide](https://docs.astral.sh/uv/getting-started/installation/).

## Installation

### Install from GitHub

```bash
uv tool install git+https://github.com/super-newbie94/prompt-picker.git
```

Upgrade to the latest commit:

```bash
uv tool install --force git+https://github.com/super-newbie94/prompt-picker.git
```

### Install from a local clone

```bash
git clone https://github.com/super-newbie94/prompt-picker.git
cd prompt-picker
uv tool install .
```

Both installed commands are equivalent:

```bash
prompt --version
pmt --version
```

The short command is `pmt` because macOS may already provide a command named
`pp`.

Uninstall:

```bash
uv tool uninstall prompt-picker-cli
```

## Command help

All of these help entry points are available:

```bash
prompt help
prompt --help
prompt -h
prompt add --help
prompt doctor --help
pmt --help
```

## Search prompts

Browse the complete library:

```bash
prompt
```

Start with a query:

```bash
prompt code review
pmt weekly report
```

Inside the selector:

- Type to search the title, tags, description, and body.
- Use `↑` / `↓` to move.
- Press `Enter` to print and copy the body.
- Press `Esc` to cancel.
- Use the right pane to preview metadata and the complete prompt.

Status messages go to standard error, while the selected body goes to standard
output, so piping remains predictable:

```bash
prompt summary > selected-prompt.txt
```

Searching existing prompts is entirely offline and needs neither an API key nor
a network connection.

## Add a prompt

### Read from the clipboard

Copy one complete prompt and run:

```bash
prompt add
```

Prompt Picker will:

1. Read the clipboard.
2. Reject empty or duplicate bodies.
3. Ask before sending the body to DeepSeek.
4. Extract `title`, `tags`, and `description`.
5. Preview the metadata and original body.
6. Ask again before saving the Markdown file.

### Read from standard input

```bash
prompt add --stdin
```

Paste multiple lines and press `Ctrl-D`, or pipe existing clipboard content:

```bash
pbpaste | prompt add --stdin
```

Confirmations are read from the controlling terminal and do not consume the
piped body.

## Configure the DeepSeek API key

Never put a real key in the repository, Git history, a shell command history,
or a chat message.

Enter a new key safely in zsh:

```bash
read -s "DEEPSEEK_API_KEY?Enter your new DeepSeek API key: "
export DEEPSEEK_API_KEY
echo
prompt doctor
```

The input is hidden and applies only to the current terminal session.

Prompt Picker currently uses:

- API: `https://api.deepseek.com/chat/completions`
- Model: `deepseek-v4-flash`
- JSON Output
- Non-thinking mode

> After confirmation, `prompt add` sends the complete prompt body to DeepSeek.
> Do not send confidential, personal, or otherwise sensitive material unless
> you accept that data-processing boundary.

## Prompt storage

The default directory is:

```text
~/.config/prompt-picker/prompts/
```

Each prompt is one Markdown file:

```markdown
---
title: Code review
tags: development, review, security
description: Check code quality, defects, and security risks
---

You are a senior code reviewer.

Review the code I provide and return a structured report.
```

You can add, edit, and remove these files with any text editor. Supported
frontmatter fields are:

- `title`: required.
- `tags`: optional; separate values with English or Chinese commas.
- `description`: optional.

Only the body after the frontmatter is printed when selected.

## Diagnostics

```bash
prompt doctor
```

It checks:

- Python version
- `fzf`
- `pbcopy`
- `pbpaste`
- whether `DEEPSEEK_API_KEY` exists
- whether the prompt directory is writable

Diagnostics report only the presence of the key, never its value.

## Troubleshooting

### `fzf` is missing

```bash
brew install fzf
```

### The prompt library is empty

Copy a prompt and run:

```bash
prompt add
```

You can also create a valid Markdown file directly in the default directory.

### DeepSeek authentication fails

Check safely whether the environment variable exists:

```bash
test -n "$DEEPSEEK_API_KEY" && echo "set"
```

This command does not print the key.

### DeepSeek is rate-limited or unavailable

Retry `prompt add` later. Failed and cancelled imports never create partial
files.

## Development

Run the test suite:

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Build the source distribution and wheel:

```bash
uv build
```

Tests use fake commands and mocked HTTP responses. They do not read the real
clipboard, call DeepSeek, or consume API quota.

Read [CONTRIBUTING.md](CONTRIBUTING.md) before contributing. Report security
issues privately by following [SECURITY.md](SECURITY.md).

## License

Prompt Picker is available under the [MIT License](LICENSE).

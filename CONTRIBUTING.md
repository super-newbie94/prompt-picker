# Contributing to Prompt Picker

Thank you for improving Prompt Picker. Small, focused changes are easiest to
review and maintain.

## Before you start

- Search existing issues before opening a new one.
- Use a GitHub issue to discuss behavior changes that affect the command
  interface or Markdown format.
- Never include API keys, private prompts, personal information, or company
  data in an issue, test fixture, commit, or pull request.
- Follow the [Code of Conduct](CODE_OF_CONDUCT.md).

## Development environment

You need:

- macOS
- Python 3.11 or newer
- [`fzf`](https://github.com/junegunn/fzf)
- [`uv`](https://docs.astral.sh/uv/)

Clone and install the project:

```bash
git clone https://github.com/super-newbie94/prompt-picker.git
cd prompt-picker
brew install fzf
uv tool install --force .
```

Prompt Picker currently has no third-party Python runtime dependencies.

## Make a change

1. Create a focused branch from `main`.
2. Add or update tests before changing behavior.
3. Keep the Markdown prompt format backward compatible unless the change has
   been discussed first.
4. Use clear commit messages that explain the intent.
5. Update both README files when user-facing behavior changes.

## Verify locally

Run the complete test suite:

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Build the source distribution and wheel:

```bash
uv build
```

For command-line changes, reinstall and check the relevant command:

```bash
uv tool install --force .
prompt help
```

Tests must not access the real clipboard, call DeepSeek, or require a real API
key.

## Open a pull request

Include:

- A concise summary of the problem and solution.
- Tests for behavior changes.
- Documentation for user-facing changes.
- The commands you ran to verify the change.

Keep unrelated refactoring out of the pull request. By submitting a
contribution, you agree that it is licensed under the project's
[MIT License](LICENSE).

## Report security issues

Do not open a public issue for a vulnerability or leaked credential. Follow
[SECURITY.md](SECURITY.md) instead.

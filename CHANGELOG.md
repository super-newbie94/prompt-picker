# Changelog

All notable changes to this project will be documented in this file.

The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## 0.1.0 - 2026-07-31

### Added

- Fuzzy terminal search across prompt titles, tags, descriptions, and bodies.
- Interactive selection and preview powered by `fzf`.
- Output of the selected body to stdout and the macOS clipboard.
- Local Markdown prompt storage with validated frontmatter.
- Clipboard and stdin import flows for one complete prompt at a time.
- DeepSeek metadata extraction that preserves the original prompt body.
- Environment diagnostics through `prompt doctor`.
- Built-in root and subcommand help, including the `prompt help` alias.
- `prompt` and `pmt` console commands.

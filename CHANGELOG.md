# Changelog

All notable changes to this project will be documented in this file.

The format is intentionally simple and optimized for release notes and repository readers.

## [Unreleased]

## [0.1.1] - 2026-10-12

### Changed

- SKILL.md no longer contains a local absolute path.

## [0.1.0] - 2026-04-03

### Added

- Initial `lark-report-publisher` skill
- A reusable publishing layer for Feishu Doc creation, doc append, and Drive uploads
- `scripts/publish_to_lark.py` to centralize route selection and `lark-cli` invocation
- Support for fuzzy destination lookup through `--destination-query`
- Bilingual README, installer, and source-available license files

# Spec Delta

## MODIFIED Requirements

### Requirement: PlatynUI pre-release install stays explicit in uv form

rf-platynui SHALL show its install in uv form with a version range whose lower bound is a verified dev build: `uv add "robotframework-PlatynUI>=0.14.0.dev26,<0.15"` (with `[cli]` where the CLI is needed). It SHALL NOT recommend `--prerelease allow` or an exact `==…devN` pin, because PlatynUI deletes old dev builds. It SHALL keep the warning that an install without a version resolves 0.9.2. pip equivalents MAY appear only as a labelled pip alternative.

#### Scenario: uv-form pin and footgun warning
- **WHEN** rf-platynui `SKILL.md` installation block is read
- **THEN** it shows a `uv add` command with `robotframework-PlatynUI>=0.14.0.dev26,<0.15` (optionally with an extra)
- **AND** it warns that an install without a version gets 0.9.2 without `PlatynUI.BareMetal`

#### Scenario: No exact dev pin or global opt-in
- **WHEN** the rf-platynui skill and its references are searched for `robotframework-PlatynUI==` and `--prerelease allow`
- **THEN** neither appears as an install recommendation

#### Scenario: Repository uses the same range
- **WHEN** `pyproject.toml`, `.github/workflows/ci.yml` and `eval/fixtures/sut-platynui/pyproject.toml` are read
- **THEN** each requires PlatynUI with the range `>=0.14.0.dev26,<0.15`, and `uv lock` resolves it without a prerelease setting

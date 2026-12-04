# Spec Delta

## MODIFIED Requirements

### Requirement: The hook is installed for supported providers
An installer SHALL register the Stop hook for Claude Code, Codex, and Antigravity idempotently as a command that runs `handoff-route` with `python3`, SHALL install the Pi trigger in Pi's global extension directory idempotently, and SHALL tell the user that Codex requires trusting the new hook once and that Pi and Antigravity sessions opened before installation do not route until they reload or restart. It MUST NOT mark the hook as trusted on the user's behalf.

#### Scenario: Installer runs twice
- **WHEN** the installer is run twice on a machine where no provider had a handoff Stop hook registered
- **THEN** each provider has exactly one registration of the Stop hook, which runs `handoff-route` with `python3`
- **AND** Pi's extension directory contains exactly one handoff trigger

#### Scenario: Codex trust is left to the user
- **WHEN** the installer registers the Codex hook
- **THEN** it prints that the hook must be trusted in Codex and does not edit Codex trust state

## ADDED Requirements

### Requirement: The installer requires Python 3.9
The installer SHALL check `python3` before changing anything. When `python3` is missing or reports a version older than 3.9, it SHALL exit non-zero with a message that Python 3.9 or later is required, and MUST NOT install any file or change any hook registration.

#### Scenario: Python is missing
- **WHEN** the installer runs and no `python3` command is on `PATH`
- **THEN** it exits non-zero naming Python 3.9 or later as required, and no file or hook registration is changed

#### Scenario: Python is too old
- **WHEN** the installer runs and `python3` reports version 3.8
- **THEN** it exits non-zero showing the found version and naming Python 3.9 or later as required, and no file or hook registration is changed

### Requirement: The installer replaces the bash hook registration
When Claude Code, Codex, or Antigravity has the handoff Stop hook registered as `bash "<handoff dir>/handoff-route"`, the installer SHALL remove that registration and leave exactly one handoff Stop hook that runs with `python3`. It SHALL keep unrelated hooks and other fields unchanged, and SHALL keep the Codex handler's `statusMessage` rules.

#### Scenario: Upgrade from the bash entry point
- **WHEN** the installer runs where each of the three providers has the handoff Stop hook registered with `bash` next to an unrelated Stop hook
- **THEN** each provider has exactly one handoff Stop hook, which runs `handoff-route` with `python3`, and the unrelated hook is unchanged

#### Scenario: Custom Codex name survives the upgrade
- **WHEN** the old Codex handoff handler has a non-blank custom `statusMessage`
- **THEN** the new handler keeps that name

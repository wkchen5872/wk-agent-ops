## MODIFIED Requirements

### Requirement: Host commands are rewritten only after the Python hook runs
Setup, repair, and standalone Copilot registration SHALL deploy the Python hook and confirm that it runs before writing host commands. If the check fails, they SHALL report the failure and stop without removing any deployed file.

#### Scenario: Copilot registration on a Bash-only deployment
- **WHEN** `update copilot-hooks` runs on a machine that still has only the previous Bash deployment and global host settings still run the shell hook
- **THEN** the Python hook is deployed first, the written Copilot commands run it, the previous `telegram-notify.sh` and `lib/` stay so global host commands keep working, and the output tells the user to run install or fix-hooks

#### Scenario: Self-check fails
- **WHEN** the deployed Python hook cannot import its package during install
- **THEN** install reports the failure, the deployed `telegram-notify.sh` and `~/.config/ai-notify/lib/` are left as they were, and host commands are not rewritten

## REMOVED Requirements

### Requirement: The shell hook forwards to the Python hook
**Reason**: The handoff runtime, hosts, Pi, and the Codex checker all run `telegram-notify.py` directly; the transition forwarder has no caller left.
**Migration**: Copilot hooks in other repositories that still run `bash "<…>/telegram-notify.sh"` are rewritten by running `update copilot-hooks` in each of those repositories.

## ADDED Requirements

### Requirement: Deployment removes the transition files
Deployment SHALL NOT deploy a shell hook. After registration, setup SHALL remove the deployed `hooks/telegram-notify.sh` and `~/.config/ai-notify/lib/` only when it confirms that no global host setting, installed Pi extension, or current-repository Copilot hook runs the shell hook. Otherwise, including an unreadable setting, it SHALL keep them and name each file with what to do. After removing them, it SHALL remind the user about Copilot hooks in other repositories.

#### Scenario: Upgrade from a deployment with the forwarder
- **WHEN** install runs where `telegram-notify.sh` and `~/.config/ai-notify/lib/` are deployed and, after registration, every existing setting in scope is readable and none runs the shell hook
- **THEN** both are removed, `telegram-notify.py` runs, and the output reminds the user about Copilot hooks in other repositories

#### Scenario: Fresh install
- **WHEN** install runs on a machine without a previous deployment
- **THEN** no shell hook and no `lib/` directory are created and no Copilot reminder is printed

#### Scenario: Only some hosts installed
- **WHEN** install runs where only Claude Code is installed, the shell hook and `lib/` are deployed, and, after registration, every existing setting in scope is readable and none runs the shell hook
- **THEN** the other hosts are reported as not detected and both transition files are removed

#### Scenario: Current repository Copilot left on the previous form
- **WHEN** `update types` runs and the current repository's Copilot hooks still run the shell hook
- **THEN** the shell hook and `lib/` are kept and the output names that file and `update copilot-hooks`

#### Scenario: Install skips the current repository Copilot
- **WHEN** install runs, the user declines Copilot registration, and the current repository's Copilot hooks still run the shell hook
- **THEN** the shell hook and `lib/` are kept and the output names that file and `update copilot-hooks`

#### Scenario: Standalone Copilot registration removes the last use
- **WHEN** global hosts and Pi already run the Python hook, only the current repository's Copilot hooks still run the shell hook, and `update copilot-hooks` runs there
- **THEN** the Copilot entries are rewritten, the shell hook and `lib/` are removed, and the reminder about other repositories is printed

#### Scenario: Unreadable setting keeps the transition files
- **WHEN** `~/.claude/settings.json` exists but is not valid JSON
- **THEN** registration reports that file as before, the shell hook and `lib/` are kept, and the output names the file and says to fix it and run setup again

#### Scenario: Previous form still recognized
- **WHEN** the current repository's Copilot hooks still run `bash "<…>/telegram-notify.sh"` and `update copilot-hooks` runs there
- **THEN** each entry is rewritten in place to the Python form

# Spec Delta

## ADDED Requirements

### Requirement: A design loop has a fixed round limit
A design loop SHALL stop automatic repair after 3 rounds: when the third design review returns `changes-required`, the hook SHALL notify the user instead of asking the author to continue. The limit is not read from `roles.yaml` or `workflows.yaml`.

#### Scenario: Third design review asks for changes
- **WHEN** the third review of a design loop returns `changes-required`
- **THEN** the user is notified that the round limit was reached and the author receives no message

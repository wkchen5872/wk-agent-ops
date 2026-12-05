## MODIFIED Requirements

### Requirement: The example roles file has a design review template
The example roles file SHALL include a `design_review` template. The design reviewer's prompt SHALL be built in: it calls `change-design-review` in the reviewer tool's syntax and passes the change, round, commit, report directory, previous report, handoff writer, and author line, followed by the template's `instructions` when it has any.

#### Scenario: New repository gets the template
- **WHEN** the project installer creates `roles.yaml` from the example
- **THEN** `handoff-doctor` checks a `design_review` role, and the reviewer opened by `handoff-start <id> --design` is given a prompt that starts with the `change-design-review` call

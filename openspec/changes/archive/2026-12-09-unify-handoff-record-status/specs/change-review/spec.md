# Spec Delta

## MODIFIED Requirements

### Requirement: A loop round saves its report and writes a handoff record
A review launched as a handoff loop round SHALL save its report in the directory its instruction names, then record the result with `handoff-write` as a `review` record carrying the reviewed `head`, the saved report's path, a note, and the verdict as its `status`: `done` for `pass`, `failure` for `changes-required`, `blocked` for `blocked`. A loop round SHALL NOT read or post to a pull request. When the report cannot be saved, no review record SHALL be written.

#### Scenario: Changes required in a loop round
- **WHEN** a loop round returns `changes-required` and its instruction names the report directory
- **THEN** the report is saved in that directory and the review record has `status: failure` and that path as its `report`
- **AND** nothing is posted to any pull request

#### Scenario: Report cannot be saved
- **WHEN** a loop round's report cannot be written to the directory its instruction names
- **THEN** no review record is written, the review reports the failed write and its cause, and the complete report is returned in the reply
- **AND** it writes the report to no other location

#### Scenario: Passing round with pending final acceptance
- **WHEN** a loop round's verdict is `pass` and tasks remain pending final acceptance
- **THEN** the review record is written with `status: done` and the saved report as its `report`, and that report lists the pending tasks

#### Scenario: Branch has an open pull request
- **WHEN** a loop round reviews commit X and the branch has an open pull request
- **THEN** the round neither reads nor posts to that pull request, and the review record is written as usual

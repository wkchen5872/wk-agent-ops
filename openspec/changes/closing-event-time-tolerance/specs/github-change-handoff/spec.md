## ADDED Requirements

### Requirement: The closing event behind a closed state is chosen by one rule
The source of an Issue's current closed state SHALL be taken from one read that returns the Issue's state, its close time, and its close and reopen events together. The last of those events SHALL count only when the Issue is closed, the event is a close, and its time is not earlier than the close time and at most five seconds later. Otherwise the source SHALL be unknown, and an earlier event MUST NOT be used. The time window is a heuristic, and the tool reference SHALL state its known limit.

#### Scenario: Event recorded one second after the close time
- **WHEN** one read returns the Issue closed at 22:54:40Z and a single close event at 22:54:41Z that names pull request #8
- **THEN** pull request #8 is the source of the current closed state

#### Scenario: Event at the close time
- **WHEN** one read returns the Issue closed at 16:00:00Z and its last event is a close at 16:00:00Z by a person
- **THEN** the manual close by that person is the source

#### Scenario: Stale event from an earlier close
- **WHEN** one read returns the Issue closed at 10:00:03Z and the only event returned is a close at 10:00:00Z that names pull request #12
- **THEN** the event does not count, because it is earlier than the close time, and pull request #12 is not named as the source

#### Scenario: Known limit of the time window
- **WHEN** pull request #12 closed the Issue at 10:00:00Z, it was reopened at 10:00:01Z and closed by a person at 10:00:02Z, and one read returns the Issue closed at 10:00:02Z with only the pull request's close event, recorded late at 10:00:03Z
- **THEN** the event counts, because it is one second after the close time, and pull request #12 is reported as the source; this accepted limit is stated in the tool reference

#### Scenario: Late earlier event outside the window
- **WHEN** the same history is read as the Issue closed at 10:00:02Z with only the pull request's close event, recorded at 10:00:08Z
- **THEN** the event does not count and pull request #12 is not named as the source

#### Scenario: Event more than five seconds after the close time
- **WHEN** one read returns the Issue closed at 10:00:00Z and its last event is a close at 10:00:06Z
- **THEN** the event does not count

#### Scenario: Last event is a reopen
- **WHEN** one read returns the Issue closed and the last close or reopen event returned is a reopen
- **THEN** no event counts and no earlier close is used

### Requirement: A read without a qualifying closing event is repeated once
When a successful read shows the Issue closed but no event that counts, the same read SHALL be made once more after a short wait, and only the second reply SHALL decide — its state, its close time, and its events. A read that fails, and a tool that cannot read closing events, SHALL give an unknown source without a repeat. There MUST NOT be a third read. The result SHALL carry the state, close reason, and close time of the read it was decided on.

#### Scenario: Event appears on the second read
- **WHEN** the first read returns the Issue closed at 22:54:40Z with no events, and the second returns the same close time with a close at 22:54:41Z that names pull request #8
- **THEN** pull request #8 is the source, and two reads were made

#### Scenario: Neither read has a qualifying event
- **WHEN** both reads return the Issue closed at 10:00:03Z with only a close at 10:00:00Z that names pull request #12
- **THEN** the source is unknown, exactly two reads were made, and pull request #12 is not named

#### Scenario: Second read shows a later manual close
- **WHEN** the first read returns the Issue closed at 10:00:03Z with only a close at 10:00:00Z that names pull request #12, and the second returns that close, a reopen at 10:00:01Z, and a close at 10:00:03Z by a person
- **THEN** the manual close is the source

#### Scenario: Second read ends in a reopen
- **WHEN** the first read returns the Issue closed with no events, and the second returns the Issue open with a close followed by a reopen
- **THEN** the result carries the open state and names no source

#### Scenario: Second read shows a new close
- **WHEN** the first read returns the Issue closed at 10:00:00Z with no events, and the second returns it closed at 10:00:20Z with a last event that is a close at 10:00:20Z by a person
- **THEN** the result carries the 10:00:20Z close time and the manual close as its source, and nothing from the first read is used

#### Scenario: Second read is closed but ends in a reopen
- **WHEN** the first read returns the Issue closed at 10:00:02Z with no events, and the second returns it closed at 10:00:02Z with a close at 10:00:03Z that names pull request #12 followed by a reopen
- **THEN** the source is unknown, two reads were made, and the close before the reopen is not used

#### Scenario: Second read shows a new close with another reason
- **WHEN** the first read returns the Issue closed as completed with no events, and the second returns it closed as not planned at a later close time with a last event that is a close by a person at that time
- **THEN** the result carries not planned, the later close time, and the manual close as its source

#### Scenario: First read fails
- **WHEN** the first read ends in an error or a timeout
- **THEN** the source is unknown, the failure is reported, and no second read is made

#### Scenario: Tool cannot read closing events
- **WHEN** the selected tool has no way to read an Issue's close and reopen events
- **THEN** the source is unknown, the missing capability is reported, and no read is attempted or repeated

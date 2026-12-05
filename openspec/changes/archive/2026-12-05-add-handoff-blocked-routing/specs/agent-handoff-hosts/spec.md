## RENAMED Requirements

- FROM: `### Requirement: herdr-app messages go only to the role's own idle agent`
- TO: `### Requirement: herdr-app messages go only to the role's own agent when it can take input`

## MODIFIED Requirements

### Requirement: herdr-app messages go only to the role's own agent when it can take input
Before messaging a herdr-app role, the loop SHALL confirm, from an `hc get` that succeeded, that its terminal is live, still runs the role's harness, and reports idle, done, or working. Delivery SHALL count only when the agent starts a turn. A blocked agent SHALL NOT be answered: the user SHALL get one attention notice naming the space and tab, and the record SHALL stay unprocessed for a later retry.

#### Scenario: Message to the implementer
- **WHEN** a `changes-required` review is processed and the implementer's terminal is idle
- **THEN** the message is delivered to that terminal and the record is marked processed

#### Scenario: Message to a working agent
- **WHEN** a round is due and the reviewer's terminal reports working
- **THEN** the message is sent to that terminal

#### Scenario: Agent waits on a permission prompt
- **WHEN** the reviewer reports blocked with kind permission and a message is due
- **THEN** no text is sent, one attention notice names the reviewer's space and tab, and the record stays unprocessed

#### Scenario: Terminal no longer runs the agent
- **WHEN** the reviewer's terminal has finished or runs another program
- **THEN** no text is sent and the delivery is treated as failed

#### Scenario: Terminal query fails
- **WHEN** `hc get` exits non-zero, even with a readable answer
- **THEN** no text is sent and the delivery is treated as failed

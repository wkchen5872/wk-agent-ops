## MODIFIED Requirements

### Requirement: Execution channels preserve equivalent handoff guarantees
Issue, PR, Review, and comment operations SHALL use an available, already configured gh or GitHub MCP with explicit target and operation context. Commit and push SHALL use native Git. Shared templates, duplicate reconciliation, ownership, version evidence, and user authorization SHALL remain equivalent across execution channels without requiring a new adapter framework. Missing capability SHALL be reported honestly; installation and authentication configuration MUST NOT be changed automatically.

#### Scenario: gh is unavailable but MCP is usable
- **WHEN** an authorized operation can be performed by an available configured MCP and gh is unavailable
- **THEN** the workflow may select that MCP after verifying its own target and capability
- **AND** gh or a custom preflight script is not an additional prerequisite

#### Scenario: Neither channel can perform the operation
- **WHEN** no available configured client has the required capability or the operation is explicitly denied
- **THEN** the workflow reports the missing prerequisite or denial and stops the affected operation
- **AND** it does not install a tool, change authentication, or claim success

#### Scenario: Request is retried after uncertain remote response
- **WHEN** a write times out without a confirmed remote result
- **THEN** the workflow reconciles existing Issue, PR, review, or remote-ref state before any retry, including a retry through another channel
- **AND** an unresolved result is reported instead of blindly repeating the write

#### Scenario: Managed documentation includes a diagram
- **WHEN** an earlier installation includes a managed handoff guide and its workflow diagram
- **THEN** upgrade applies the installer's guidance retirement rules and the entry skills remain independently usable

#### Scenario: Existing custom preflight is retired
- **WHEN** the new workflow is installed for a new or existing project
- **THEN** the old identity-check script is no longer installed or required by Skills, rules, or the protocol
- **AND** unrelated or locally modified project scripts and authentication configuration are preserved rather than indiscriminately deleted

#### Scenario: Both channels are usable
- **WHEN** gh and a GitHub MCP can both perform an authorized operation and no instruction names one
- **THEN** the workflow uses gh
- **AND** it considers the MCP only when gh is unavailable before the write, never after gh denied the operation or left its result uncertain

## REMOVED Requirements

### Requirement: Integration guide describes workflow touchpoints instead of post formats
**Reason**: 各團隊自行安排 GitHub 協作時點。
**Migration**: 操作規則直接查已安裝的 Issue、PR 或審查 Skill；團隊自己的流程由專案維護。

### Requirement: Define stage accepts Issue-first and Change-first entry
**Reason**: 共用開發流程不再規定 Issue 與 Change 的建立順序或階段交接。
**Migration**: 保留本機開立規格、實作、審查與收尾四階段；團隊依需要選用既有 Skills。

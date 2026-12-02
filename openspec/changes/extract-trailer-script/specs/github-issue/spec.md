# Spec Delta

## ADDED Requirements

### Requirement: Delegated Issue operations name the agent that posts
When operating for a caller, the Issue agent SHALL write the trailer with its own tool and model, and SHALL accept no tool or model from the caller. An unknown own model SHALL omit the model line and be reported without blocking. When the supplied content already ends with a trailer, the agent SHALL replace it with its own and MUST NOT write two.

#### Scenario: Issue agent posts a progress comment
- **WHEN** a Codex session using `gpt-6.1-terra` delegates a progress comment to the Issue agent, which runs on `gpt-5.6-terra`
- **THEN** the comment ends with `Co-Authored-By: Codex <noreply@openai.com>` and `AI-Assisted-By: gpt-5.6-terra`
- **AND** it does not name `gpt-6.1-terra`

#### Scenario: Agent's own model is unknown
- **WHEN** the Issue agent cannot establish its own model
- **THEN** it posts with the `Co-Authored-By` line alone and reports the omitted model line

## REMOVED Requirements

### Requirement: Delegated Issue operations keep the caller's identity
**Reason**: Reversed. The agent that performs the write is the one recorded, for commits, Issues, and pull requests alike.
**Migration**: Callers stop passing `tool` and `model`. Posts made through the Issue agent carry the Issue agent's tool and model. See "Delegated Issue operations name the agent that posts".

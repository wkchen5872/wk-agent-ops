# Spec Delta

## MODIFIED Requirements

### Requirement: PR delivery writes may be delegated to the PR agent
During authorized PR delivery, the completion workflow SHALL be allowed to delegate `github-pr update` and the Closure reply to the dedicated PR agent, passing the target, the delivered head, and the caller's own tool and model; readback and final-head rules SHALL apply unchanged.

#### Scenario: Delegated Closure keeps the caller as Author
- **WHEN** the finish session delegates the Closure reply
- **THEN** the Closure's trailer names the finish session's tool and model, not the PR agent's

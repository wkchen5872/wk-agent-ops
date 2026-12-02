## ADDED Requirements

### Requirement: Both installed resolver copies come from one maintained source
The installer SHALL distribute a single maintained resolver source as an executable file at scripts/resolve-repo inside each installed repo-issue and repo-pr skill. Each delivered copy SHALL be byte-identical to the source and usable independently of the other skill and the source checkout.

#### Scenario: Fresh install
- **WHEN** the project skills are installed into an empty target
- **THEN** both provider skill directories contain both executable resolver copies and each matches the maintained source

#### Scenario: Upgrade and repeat install
- **WHEN** the installer runs on a target with previously shipped resolver copies and is run again
- **THEN** the four installed paths remain executable and byte-identical to the maintained source

#### Scenario: Only one installed skill is available
- **WHEN** an installed Issue or PR skill is copied alone to a checkout with a known remote
- **THEN** its local resolver reports the expected repository with the existing output fields and exit status

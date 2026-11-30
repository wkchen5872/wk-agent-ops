## MODIFIED Requirements

### Requirement: An SSH host alias is replaced only when it can be read statically
For a remote reached over SSH the resolver SHALL confirm the host only when nothing it can read could change it, or exactly one entry that certainly applies maps it statically. Files named by a top-level `Include` SHALL be read as part of the configuration. A `Match` or canonicalization directive, an `Include` it cannot follow statically, an unreadable file, a possibly applying entry, several applicable `HostName` values, substitution tokens, or a replaced SSH command SHALL make it unconfirmed.

#### Scenario: Alias mapped statically
- **WHEN** the remote is `git@work:acme/widgets.git` and the only applicable entry is `Host work` with `HostName github.com`, with no `Match` or canonicalization directive in any configuration file read
- **THEN** the resolver reports host `github.com` as confirmed

#### Scenario: Dotted alias
- **WHEN** the remote host is `gh.work` and the only applicable entry maps `Host gh.work` to `github.com`
- **THEN** the resolver reports host `github.com` as confirmed

#### Scenario: Configuration uses Match or Include
- **WHEN** an SSH configuration file contains a `Match` directive, or an `Include` directive the resolver cannot follow statically
- **THEN** every host reached over SSH is reported as written, marked unconfirmed, with platform `unknown`

#### Scenario: Dotted host matched by a wildcard entry
- **WHEN** the remote is `git@github.com:acme/widgets.git` and the configuration has `Host *.com` with a `HostName`
- **THEN** the resolver does not report `github.com` as confirmed as written; it applies that entry when it is the only applicable one and static, and otherwise reports the host unconfirmed

#### Scenario: Earlier entry also applies
- **WHEN** a wildcard entry with a `HostName` precedes the literal `Host work` entry and both apply to `work`
- **THEN** the resolver reports the host as unconfirmed

#### Scenario: Wildcard entry without a HostName
- **WHEN** the only applicable entry is `Host *` setting options other than `HostName`
- **THEN** a dotted host is confirmed as written

#### Scenario: Dotless host without a mapping
- **WHEN** the remote host is `work` and no entry maps it
- **THEN** the resolver reports the host as unconfirmed

#### Scenario: Configuration cannot be read
- **WHEN** an SSH configuration file exists but cannot be read
- **THEN** every host reached over SSH is reported unconfirmed

#### Scenario: HTTPS remote
- **WHEN** the remote is `https://github.com/acme/widgets.git` and the SSH configuration contains `Match` directives
- **THEN** the resolver reports `github.com` as confirmed, because SSH configuration does not apply to it

#### Scenario: Only entry uses a negated pattern
- **WHEN** the only entry with a `HostName` that could apply to the host lists a negated pattern
- **THEN** the resolver treats it as possibly applying and reports the host as unconfirmed, whether or not the negation excludes the host

#### Scenario: Git replaces the SSH command
- **WHEN** `core.sshCommand` is set in git configuration, or `GIT_SSH_COMMAND` or `GIT_SSH` is set in the environment
- **THEN** every host reached over SSH is reported unconfirmed
- **AND** the resolver neither runs nor prints the replacement command

#### Scenario: HTTPS remote keeps its confirmation
- **WHEN** the remote is reached over HTTPS and the SSH configuration has an `Include` the resolver cannot follow
- **THEN** the host is confirmed as written

#### Scenario: System default configuration
- **WHEN** the system configuration consists of an `Include` of a directory glob that matches no file, followed by a `Host *` entry without a `HostName`, and the remote is `git@github.com:acme/widgets.git`
- **THEN** the resolver reports host `github.com` as confirmed and platform `github`

#### Scenario: Included file maps an alias
- **WHEN** a top-level `Include` names a file whose only applicable entry is `Host work` with `HostName github.com`
- **THEN** the resolver reports host `github.com` as confirmed for a remote that uses `work`, as it would if that entry were written in the including file

#### Scenario: Include paths
- **WHEN** a top-level `Include` lists several paths, a path relative to the configuration file's directory, a path starting with `~/`, or a glob that matches several files
- **THEN** the resolver reads every matching file in order, glob matches in lexical order, and nested top-level `Include` directives the same way

#### Scenario: Include matches nothing
- **WHEN** a top-level `Include` names a path that does not exist, or a glob that matches no file
- **THEN** the resolver treats it as including nothing and goes on

#### Scenario: Included file holds a blocking directive
- **WHEN** a file read through `Include` contains a `Match` or canonicalization directive, or a line the resolver cannot read
- **THEN** every host reached over SSH is reported unconfirmed

#### Scenario: Include inside a Host entry
- **WHEN** an `Include` directive appears after a `Host` line, in the same file or in a file that included it
- **THEN** every host reached over SSH is reported unconfirmed

#### Scenario: Include path cannot be read statically
- **WHEN** an `Include` path contains a substitution token, an environment variable, a quote, or another user's home directory
- **THEN** every host reached over SSH is reported unconfirmed

#### Scenario: Included file cannot be read
- **WHEN** a path named by `Include` exists but cannot be read or is not a regular file
- **THEN** every host reached over SSH is reported unconfirmed

#### Scenario: Include chain is too deep or circular
- **WHEN** `Include` directives nest more than 16 levels deep, or a file is included again from within its own chain
- **THEN** every host reached over SSH is reported unconfirmed

#### Scenario: Following an Include changes nothing on disk
- **WHEN** the resolver follows `Include` directives, including a glob
- **THEN** it runs no program other than git, and the configuration files, the included files, and the working directory are unchanged

## MODIFIED Requirements

### Requirement: An SSH host alias is replaced only when it can be read statically
For a remote reached over SSH the resolver SHALL confirm the host only when nothing it can read could change it, or exactly one entry that certainly applies maps it statically. A `Match` or canonicalization directive, an unfollowed `Include`, an unreadable file, an entry that only possibly applies, several applicable `HostName` values, substitution tokens, or a git setting that replaces the SSH command SHALL make it unconfirmed. A host reached over HTTPS SHALL be confirmed as written.

#### Scenario: Alias mapped statically
- **WHEN** the remote is `git@work:acme/widgets.git` and the only applicable entry is `Host work` with `HostName github.com`, with no `Match` or canonicalization directive and no `Include` the resolver does not follow in any configuration file read
- **THEN** the resolver reports host `github.com` as confirmed

#### Scenario: Dotted alias
- **WHEN** the remote host is `gh.work`, the only applicable entry maps `Host gh.work` to `github.com`, and no `Match`, canonicalization directive, or unfollowed `Include` is present
- **THEN** the resolver reports host `github.com` as confirmed

#### Scenario: Configuration uses Match or Include
- **WHEN** an SSH configuration file contains a `Match` directive, or an `Include` directive the resolver does not follow
- **THEN** every host reached over SSH is reported as written, marked unconfirmed, with platform `unknown`

#### Scenario: Dotted host matched by a wildcard entry
- **WHEN** the remote is `git@github.com:acme/widgets.git` and the configuration has `Host *.com` with a `HostName`
- **THEN** the resolver does not report `github.com` as confirmed as written; it applies that entry when it is the only applicable one and static, and otherwise reports the host unconfirmed

#### Scenario: Earlier entry also applies
- **WHEN** a wildcard entry with a `HostName` precedes the literal `Host work` entry and both apply to `work`
- **THEN** the resolver reports the host as unconfirmed

#### Scenario: Wildcard entry without a HostName
- **WHEN** the only applicable entry is `Host *` setting options other than `HostName`, and no `Match`, canonicalization directive, or unfollowed `Include` is present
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

## ADDED Requirements

### Requirement: Include directives at global scope are followed as text
The resolver SHALL read the files named by an `Include` directive that stands at global scope, before any `Host` line of its own file and of every file that included it, and SHALL apply to their content the same rules as to the including file. When an included file ends, the scope of the including file at the `Include` line SHALL be restored. An `Include` the resolver does not follow SHALL make every host reached over SSH unconfirmed.

#### Scenario: System default configuration
- **WHEN** the system configuration consists of a global `Include` of a directory glob that matches no file, followed by a `Host *` entry without a `HostName`, and the remote is `git@github.com:acme/widgets.git`
- **THEN** the resolver reports host `github.com` as confirmed and platform `github`

#### Scenario: Included file maps an alias
- **WHEN** a global `Include` names a file whose only applicable entry is `Host work` with `HostName github.com`
- **THEN** the resolver reports host `github.com` as confirmed for a remote that uses `work`

#### Scenario: Global HostName after an Include
- **WHEN** a global `Include` names a file that opens a `Host` entry not matching the host, and the including file then sets a `HostName` before any `Host` line of its own
- **THEN** that `HostName` is treated as global and applies to the host, not as part of the included file's entry

#### Scenario: Second Include after a file that opened a Host entry
- **WHEN** the including file has two global `Include` directives and the first file opens a `Host` entry
- **THEN** the second `Include` is still at global scope and is followed

#### Scenario: Include after a Host line
- **WHEN** an `Include` directive appears after a `Host` line of its own file, or in a file that was itself included from such a place
- **THEN** it is not followed and every host reached over SSH is reported unconfirmed

#### Scenario: Included file holds a blocking directive
- **WHEN** a file read through `Include` contains a `Match` or canonicalization directive, or a line the resolver cannot read
- **THEN** every host reached over SSH is reported unconfirmed

#### Scenario: Each reported location is judged on its own
- **WHEN** the resolver reports a candidate, a push destination, and the location that push destination is read from
- **THEN** it applies these rules separately to each, using that location's own URL and transport
- **AND** the results may differ, as when a push destination over HTTPS is confirmed while its read location over SSH is not

### Requirement: Include paths are followed only when they can be settled without guessing
The resolver SHALL follow an `Include` path only when it can tell which files it names: an absolute path, a path relative to the directory of the configuration the chain started from, or, in a user configuration, a `~/` path, with `*` and `?` only in the last component. Any other path, a file it cannot read, a directory on the way it cannot enter, a wildcard's directory it cannot list, a chain deeper than 16 files, or a file repeated within its chain SHALL make the host unconfirmed.

#### Scenario: Several paths on one line
- **WHEN** a global `Include` lists two paths separated by whitespace
- **THEN** both files are read

#### Scenario: Relative path in a nested file
- **WHEN** a file in another directory, included from the user configuration, has a global `Include` with a relative path, and files of that name exist both beside it and in the user configuration's directory
- **THEN** the file in the user configuration's directory is read

#### Scenario: Wildcard matching several files
- **WHEN** a global `Include` uses a wildcard in its last component that matches several files
- **THEN** every match is read, and the result does not depend on the order in which they are read

#### Scenario: Path that names nothing
- **WHEN** a path without wildcards does not exist and every directory leading to it can be entered
- **THEN** the resolver treats it as including nothing and goes on, whether or not those directories can be listed

#### Scenario: Wildcard that matches nothing
- **WHEN** a wildcard matches no file, every directory leading to it can be entered, and the directory it is expanded in can be listed
- **THEN** the resolver treats it as including nothing and goes on

#### Scenario: Directory cannot be entered
- **WHEN** a directory leading to an `Include` path exists but cannot be entered
- **THEN** every host reached over SSH is reported unconfirmed

#### Scenario: Wildcard in a directory that cannot be listed
- **WHEN** a wildcard would be expanded in a directory that can be entered but not listed
- **THEN** every host reached over SSH is reported unconfirmed, because an empty result cannot be told from an unreadable one

#### Scenario: Path syntax the resolver does not interpret
- **WHEN** an `Include` line contains a `#`, or a path contains a backslash, a quote, a substitution token, an environment variable, a brace or bracket pattern, a wildcard in a directory component, `~user`, or `~/` in the system configuration
- **THEN** every host reached over SSH is reported unconfirmed

#### Scenario: File name with unusual characters
- **WHEN** a wildcard matches a file whose name contains a space or a line break
- **THEN** that file is read as one file

#### Scenario: Included file cannot be read
- **WHEN** a path named by `Include` exists but cannot be read or is not a regular file
- **THEN** every host reached over SSH is reported unconfirmed

#### Scenario: Chain depth
- **WHEN** `Include` directives nest sixteen files deep
- **THEN** all sixteen are read
- **AND** a seventeenth level, or a file included again within its own chain, makes every host reached over SSH unconfirmed

#### Scenario: Following an Include changes nothing and runs nothing
- **WHEN** the resolver follows `Include` directives, including a wildcard
- **THEN** it starts no program other than git, and the configuration files, the included files, and the working directory are unchanged

#### Scenario: Host patterns are still not expanded
- **WHEN** a configuration with a wildcard `Include` also has a `Host *` entry and the working directory contains files
- **THEN** the `Host` pattern is matched against the host and is not expanded into file names

#### Scenario: Text after a comment mark is never a path
- **WHEN** a global `Include` names a missing file followed by `#` and the name of an existing file that maps the host elsewhere
- **THEN** the existing file is not read as an included file and every host reached over SSH is reported unconfirmed

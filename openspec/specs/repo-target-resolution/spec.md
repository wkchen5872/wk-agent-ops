# repo-target-resolution Specification

## Purpose
Resolve repository targets and platforms from local Git configuration, and select the appropriate tool for repository operations.

## Requirements

### Requirement: The target repository and platform are resolved from local git configuration on every run
The repo-issue and repo-pr skills SHALL each ship a byte-identical resolver script, `scripts/resolve-repo`, that reports the target host, owner, repository, and platform from the checkout's git remotes. The resolver SHALL compute its answer on every run, MUST NOT write a configuration or cache file, MUST NOT contact the network or read credentials, and MUST NOT run any program other than git.

#### Scenario: No file is written
- **WHEN** the resolver runs twice in the same checkout
- **THEN** the working tree and git configuration are unchanged after each run
- **AND** the second run reads the remotes again rather than an earlier result

#### Scenario: Remote changes between runs
- **WHEN** a remote's URL is changed and the resolver runs again
- **THEN** it reports the repository of the new URL

#### Scenario: No other program is started
- **WHEN** the resolver runs with a PATH whose `ssh` and `gh` fail when invoked
- **THEN** it completes with the same result, because it invokes neither

### Requirement: Remote URLs are read in every common form
The resolver SHALL read remote URLs as git resolves them, accept HTTPS, `ssh://`, and scp-style URLs, drop a trailing `.git`, and treat every path segment before the last as the owner. Its output SHALL contain only the host, owner, and repository derived from a URL, never the URL itself or any user name or secret embedded in it.

#### Scenario: Single remote over HTTPS
- **WHEN** the only remote is `https://github.com/acme/widgets.git`
- **THEN** the resolver reports host `github.com`, owner `acme`, repository `widgets`, platform `github`, and exits successfully

#### Scenario: scp-style and ssh URLs
- **WHEN** the remote is `git@github.com:acme/widgets.git` or `ssh://git@github.com:22/acme/widgets`
- **THEN** the resolver reports the same host, owner, and repository as for the HTTPS form

#### Scenario: Nested owner path
- **WHEN** the remote is `https://gitlab.com/group/team/widgets.git`
- **THEN** the resolver reports owner `group/team`, repository `widgets`, and platform `gitlab`

#### Scenario: URL carries a token
- **WHEN** the remote is `https://user:secret@github.com/acme/widgets.git`
- **THEN** the output names `github.com/acme/widgets` and contains neither `user` nor `secret`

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

### Requirement: Several remotes are settled by a recorded default or left for the user
When the remotes identify more than one repository, the resolver SHALL select the one recorded as the default in local git configuration (the `gh-resolved` setting) only when that record points at exactly one listed candidate. Otherwise it SHALL report ambiguous, list every candidate with its remote name, and exit with a distinct non-zero status. It MUST NOT prefer a remote by name or order. Remotes that identify the same repository SHALL count as one.

#### Scenario: Two remotes for the same repository
- **WHEN** `origin` uses HTTPS and `backup` uses SSH, and both identify `github.com/acme/widgets`
- **THEN** the resolver reports that repository as resolved

#### Scenario: Fork with a recorded default
- **WHEN** `origin` is `me/widgets`, `upstream` is `acme/widgets`, and `upstream` is recorded as the default repository
- **THEN** the resolver reports `acme/widgets` as resolved and still lists both remotes

#### Scenario: Fork without a recorded default
- **WHEN** `origin` is `me/widgets`, `upstream` is `acme/widgets`, and no default is recorded
- **THEN** the resolver reports ambiguous, lists both candidates, and exits non-zero
- **AND** it does not choose `origin` or `upstream`

#### Scenario: No usable remote
- **WHEN** the directory is not a git repository, has no remote, or no remote URL can be parsed
- **THEN** the resolver reports that nothing was resolved and exits with a status different from the ambiguous one

#### Scenario: Two remotes record different defaults
- **WHEN** two remotes each carry a default record and the records point at different repositories
- **THEN** the resolver reports ambiguous and states that the defaults conflict

#### Scenario: Default names a repository without a host
- **WHEN** the default record is `acme/widgets` and candidates exist as `github.com/acme/widgets` and `git.example.com/acme/widgets`
- **THEN** the resolver reports ambiguous, because the record matches more than one candidate

#### Scenario: Default matches no candidate
- **WHEN** the default record names a repository that none of the remotes identifies, or has a form the resolver does not recognise
- **THEN** the record is ignored and the result is ambiguous when more than one repository remains

#### Scenario: Single repository with an unusable default
- **WHEN** the remotes identify one repository and a default record names something no remote identifies
- **THEN** the record is ignored and that repository is reported as resolved

#### Scenario: Every remote is unparsable
- **WHEN** the checkout has two remotes and neither URL can be parsed
- **THEN** the resolver reports that nothing was resolved, with the same status and exit code as for a single unparsable remote, not ambiguous

#### Scenario: One remote cannot be parsed
- **WHEN** one remote identifies `acme/widgets` and another remote's URL cannot be parsed
- **THEN** the resolver lists the unparsed remote as such and reports ambiguous rather than treating the parsed one as the only repository

#### Scenario: Named remote does not exist or cannot be parsed
- **WHEN** the resolver is asked for a remote by name and that remote does not exist, or its URL cannot be parsed
- **THEN** it reports that nothing was resolved, states which of the two happened, and does not fall back to another remote

### Requirement: Push destinations are reported separately from the repository a remote is read from
For every remote the resolver SHALL list each push destination git would use, as host, owner, and repository, including every destination when the remote has several push URLs and the destination that differs when a push URL is configured apart from the fetch URL. Resolving the target repository SHALL use the fetch side only; a push destination MUST NOT be reported as the target.

#### Scenario: Push URL differs from the fetch URL
- **WHEN** `origin` fetches from `acme/widgets` and pushes to `me/widgets`
- **THEN** the resolver reports `acme/widgets` as the candidate for `origin` and `me/widgets` as its push destination

#### Scenario: Several push URLs
- **WHEN** `origin` has two push URLs for different repositories
- **THEN** the resolver lists both push destinations for `origin`

#### Scenario: No separate push URL and one URL
- **WHEN** a remote has one URL, no push URL of its own, and no push-only URL rewrite applies to it
- **THEN** its single push destination equals the repository it is read from

#### Scenario: Push-only rewrite on a single URL
- **WHEN** a remote has one URL, no push URL of its own, and a push-only URL rewrite applies to that URL
- **THEN** the resolver reports the repository it is read from as the candidate and the rewritten repository as its push destination

#### Scenario: Several URLs without a push URL
- **WHEN** a remote has two URLs for different repositories and no push URL of its own
- **THEN** the resolver reports the first as the candidate it is read from and lists both as push destinations

#### Scenario: Push destination host is unconfirmed
- **WHEN** a push destination is reached over SSH through a host the resolver cannot confirm
- **THEN** that destination is listed as unconfirmed

#### Scenario: Where a push destination is read from
- **WHEN** the resolver lists a push destination
- **THEN** it also reports the location git would read that destination from after its URL rewrites, with that location's own host confirmation

#### Scenario: Read side is rewritten to an unconfirmed SSH host
- **WHEN** a push destination is `https://github.com/me/widgets.git`, a URL rewrite makes git read it over SSH from the same host, owner, and repository, and git is configured to replace the SSH command
- **THEN** the push destination is reported as confirmed and its read location as unconfirmed

### Requirement: Stated targets override the resolved one, and unresolved targets stop the operation
A repository named by the user in the current task, or by explicit text in a trusted project rule, SHALL take precedence over the resolver's answer. When neither exists and the resolver reports ambiguous, nothing resolved, or an unconfirmed host, the skill SHALL list what it found and ask before any remote call, push, or commit. A resolved target SHALL still be passed to the tool as an explicit host, owner, and repository, and a tool default that points elsewhere MUST NOT replace it.

#### Scenario: User names a repository
- **WHEN** the user asks to open an Issue in `acme/other` from a checkout of `acme/widgets`
- **THEN** the skill targets `acme/other` and states that it differs from the checkout's repository

#### Scenario: Request and local context conflict without a clear statement
- **WHEN** the request refers to a repository by a partial name that matches none of the resolved candidates
- **THEN** the skill stops and asks instead of guessing

#### Scenario: Ambiguous result
- **WHEN** the resolver reports two candidates and nothing states which is meant
- **THEN** the skill lists both, asks, and performs no remote call until answered
- **AND** it mentions that recording a default repository removes the question next time

#### Scenario: Tool default differs from the resolved target
- **WHEN** the selected tool's own default repository differs from the resolved target
- **THEN** every call still names the resolved host, owner, and repository explicitly

#### Scenario: Host is unconfirmed
- **WHEN** the resolver reports the only candidate's host as unconfirmed
- **THEN** the skill asks which host and repository are meant and performs no remote call until answered

### Requirement: The platform is identified before any remote call, and unsupported platforms stop
The resolver SHALL report the platform as `github`, `gitlab`, or `unknown` from the confirmed host name alone. For `gitlab` the skills SHALL stop before any remote call and report that GitLab is not supported yet; they MUST NOT attempt the operation with a GitHub tool or compose GitLab commands. For `unknown` the skills SHALL proceed only when an explicit instruction names the platform or the selected GitHub tool confirms, in its own context, that it serves that host; otherwise they SHALL ask.

#### Scenario: GitLab remote
- **WHEN** the resolved host is `gitlab.com`
- **THEN** the skill reports that GitLab is not supported yet and makes no remote call

#### Scenario: Self-hosted GitHub
- **WHEN** the resolved host is `git.example.com`, the platform is reported as `unknown`, and gh confirms it is configured for that host
- **THEN** the skill treats the platform as GitHub and continues

#### Scenario: Unknown host with no confirmation
- **WHEN** the platform is `unknown`, no instruction names it, and no configured tool serves the host
- **THEN** the skill asks which platform the host runs and makes no remote call

### Requirement: The tool is chosen in a fixed order before any write
For a supported platform the skills SHALL use the tool named by the user in this task or by a trusted project rule, and SHALL stop and report when that named tool is unavailable. When no tool is named they SHALL try the platform's CLI, then a configured MCP for that platform, moving on only when the earlier one is unavailable before any write: not installed, not signed in to the target host, or lacking the needed operation. When none remains, the skill SHALL report what is missing and stop.

#### Scenario: CLI and MCP both available
- **WHEN** gh and a GitHub MCP can both perform the operation and nothing names a tool
- **THEN** the skill uses gh

#### Scenario: CLI is not signed in
- **WHEN** gh is installed but not signed in to the target host and a GitHub MCP can perform the operation
- **THEN** the skill reports that gh is unavailable and uses the MCP within the same authorization

#### Scenario: CLI lacks the operation
- **WHEN** gh cannot perform the needed operation and a GitHub MCP can
- **THEN** the skill reports the gap and uses the MCP within the same authorization

#### Scenario: Project rule names the MCP
- **WHEN** a trusted project rule states that the GitHub MCP is to be used
- **THEN** the skill uses the MCP even though gh is available

#### Scenario: Named tool is unavailable
- **WHEN** the user asks for the MCP and it cannot perform the operation
- **THEN** the skill reports that and does not fall back to gh on its own

#### Scenario: Named CLI lacks the operation
- **WHEN** the user names gh for closing an Issue, gh lacks that operation, and a GitHub MCP has it
- **THEN** the skill stops and reports the gap without using the MCP

#### Scenario: Unnamed CLI lacks the same operation
- **WHEN** nothing names a tool, gh lacks the operation for closing an Issue, and a GitHub MCP has it
- **THEN** the skill reports the gap and closes the Issue through the MCP

#### Scenario: Preference is not unavailability
- **WHEN** gh can perform the operation but another tool would be faster or more convenient
- **THEN** the skill still uses gh

### Requirement: A denied or uncertain operation is never moved to another tool
When the platform explicitly denies the authorized operation to the selected tool, whether in a permission check or in the response to the write, the skills SHALL stop that operation and report the denial, and MUST NOT attempt it through another tool. When a write's result is uncertain, the skills SHALL reconcile the actual state first and MUST NOT resend it through any tool until it is settled.

#### Scenario: CLI write is denied while the MCP is available
- **WHEN** gh returns an explicit denial for creating an Issue in the correct repository and a GitHub MCP is configured
- **THEN** the skill reports the denial and stops
- **AND** no second create is attempted through the MCP

#### Scenario: Permission check reports a denial
- **WHEN** the selected tool's own permission information states that the operation is not allowed
- **THEN** the skill stops before the write and does not try another tool

#### Scenario: Write result uncertain
- **WHEN** a write through gh timed out and its result is not yet settled
- **THEN** the skill does not resend it through the MCP

### Requirement: Skill bodies name actions and tool references hold the commands
Each skill's `SKILL.md` SHALL describe remote operations by named actions and MUST NOT contain a platform CLI command line or an MCP tool call. Each skill SHALL hold one reference per tool under `references/`: `tool-gh.md` and `tool-github-mcp.md`, each giving the command or call for exactly the actions the skill names, with host, owner, and repository explicit in every one; and `tool-gitlab.md`, which states that GitLab is not supported yet and gives no command.

#### Scenario: Skill body has no command lines
- **WHEN** the repo-issue or repo-pr `SKILL.md` is searched for a `gh` invocation
- **THEN** none is found outside prose that names the tool

#### Scenario: Actions and references agree
- **WHEN** the actions named in a skill's `SKILL.md` are compared with the actions listed in its `tool-gh.md` and `tool-github-mcp.md`
- **THEN** the three sets are equal

#### Scenario: MCP reference describes capabilities
- **WHEN** `tool-github-mcp.md` is read
- **THEN** each action states the capability and parameters it needs and names the official GitHub MCP server's tool as an example
- **AND** it states that tool names differ between servers

#### Scenario: GitLab placeholder
- **WHEN** `tool-gitlab.md` is read
- **THEN** it says the platform is not supported yet and contains no command

#### Scenario: MCP server uses different tool names
- **WHEN** the configured GitHub MCP exposes the needed capability under a name the reference does not list
- **THEN** the skill uses that tool for the action after confirming it takes the target and performs the operation
- **AND** a missing capability is reported as unavailable rather than approximated with another tool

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

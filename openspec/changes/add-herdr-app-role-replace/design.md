## Context

`handoff-set --replace` asks the role's host to end the old session (`host.close_role(loop_dir, role, session, harness)`: `None` once closed, else the reason) before it writes the new settings. `xirp` deletes the session; `herdr` closes the role's own tab after checking what the pane runs. `herdr-app` returns a fixed refusal.

On `herdr-app` a role is a herdr-core terminal (`<role>.session`) in an app tab (`<role>.happ_tab`) of an app space (`<role>.happ_space`). The host already has what a close needs, used by `handoff-cleanup`: `layout()`, `_close_tab` (closes a tab the app still shows, and refuses a tab that also holds a terminal the loop did not open), and `_rm` (removes a finished terminal from herdr-core, waiting while it is still live).

Observed on the Herdr app (2026-12-06): closing a space's only tab closes the space too, and the tab's terminal stays in herdr-core as `finished` until `hc rm`.

## Goals / Non-Goals

**Goals:**

- `handoff-set --replace` works for every stage on `herdr-app`, with the same result as on `herdr`.

**Non-Goals:**

- Changing `handoff-cleanup`, `open`, or how spaces are chosen.
- Replacing a session the loop did not open (a reviewer reused with `--reviewer-session`): refused, as on `herdr`.
- Rewording the notice kept for an unconfirmed prompt, which names herdr on this host.

## Decisions

### D1: Close the role's tab, never its space

`close_role` closes only `<role>.happ_tab` with `_close_tab`, then removes the terminal with `_rm`. Another role may share the space, so the space is never closed here. When the tab was the space's last one the app closes the space by itself; the new role then gets a new space from `open`, which records it in `herdr_app.spaces` as usual. A space id that no longer exists is already skipped by cleanup.

Alternative: reuse cleanup's `close` (space when the loop owns it). Rejected: it would close the other roles that share the space.

### D2: Checks before closing

In order; each failure returns its reason and closes nothing:

1. `<role>.happ_tab` is empty: the loop did not open this session.
2. The app gives no layout: the Herdr app is not open.
3. herdr-core reports the terminal live with another harness in the foreground (`agent_of` returns a harness other than the role's): the terminal no longer runs this role. A terminal that runs the role's harness, a plain shell, or is finished or unknown to herdr-core passes.
4. `_close_tab` refuses a tab that also holds a terminal the loop did not open.

The state of the old role's work is not checked, as on the other hosts.

### D3: Running the command again finishes an interrupted close

Every step accepts its own result: a tab the app no longer shows counts as closed, and a terminal herdr-core no longer knows counts as removed. So when the tab closed but the terminal could not be removed, `handoff-set` reports that the old session was not closed and changes nothing; the same command then removes the terminal and continues.

### D4: `loop.yaml` keys

`handoff-set` already clears `<role>.session` and `pending_prompt` after the close. `<role>.happ_tab` and `happ_space` are left as they are: the next `open` for the role moves the old tab id to `happ_stale_tabs` and overwrites both, and cleanup skips a stale tab the app no longer shows. No new key.

## Risks / Trade-offs

- The user closed the old tab by hand before running the command → the missing tab counts as closed; only the terminal is removed.
- The app closes the tab but stops answering before the terminal is removed → the command stops with the reason; running it again finishes (D3).
- Between check 3 and the close, the terminal starts another program → not handled; the tab is closed. Single user, a window of a moment.

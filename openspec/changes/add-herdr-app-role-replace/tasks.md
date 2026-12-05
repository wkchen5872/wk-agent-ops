## 1. Tests first (tests/handoff/test_set_cases.py, HappReplaceCases)

- [ ] 1.1 Replace `test_replace_refused_on_herdr_app` with cases for each scenario of the new requirement, using the fake `hc` and `herdr-app`: reviewer replaced (tab closed, terminal removed, implementer's tab untouched, no `space.close`); implementer replaced with a `changes-required` review waiting (new tab opened with the repair task); foreign terminal in the tab; terminal running another agent tool; app not open; repeat after a failed `hc rm`; reused reviewer session; reviewer replaced and not reopened, then the implementer replaced as the last tab of the shared space (the fake app drops a space with its last tab): the new implementer opens through `space.new`, not `tab.new` into the old space, and no `space.close` is called. Extend the fakes only as far as these cases need.
- [ ] 1.2 Run `python3 -I -B tests/handoff/test_all.py set` and record the expected failures (Red).

## 2. Implementation

- [ ] 2.1 `hosts/herdr_app.py` `close_role`: the checks of design D2, then `_close_tab` and `_rm`, returning `None` or the reason. Reuse `layout`, `agent_of`, `_close_tab`, `_rm`; `_close_tab` and `_rm` print their own reason, so return a short reason that does not repeat it.
- [ ] 2.2 `hosts/herdr_app.py` `_space_for`: skip a role whose `session` is empty (design D5).
- [ ] 2.3 Run the `set` section until green, then `python3 -I -B tests/handoff/test_all.py` and `bash tests/test_python_lint.sh`.

## 3. Documentation

- [ ] 3.1 `docs/agent-handoff/hosts.md`: replace the "目前限制" note with how a role is replaced on `herdr-app` (its own tab is closed; the space closes with its last tab). `docs/agent-handoff/README.md`: drop the two "herdr-app 暫不支援 `--replace`" notes. Check `scripts/handoff/README.md` and the diagrams under `docs/agent-handoff/diagrams/` for the same statement.

## 4. Verification

- [ ] 4.1 `openspec validate add-herdr-app-role-replace --strict` and `bash tests/run_all.sh`.

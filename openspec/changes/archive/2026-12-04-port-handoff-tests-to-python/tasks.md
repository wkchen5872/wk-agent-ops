# Tasks

每個 task 依 `docs/agent-protocol.md` §4 與 design D7 執行：

- 搬過來的案例在現有程式上應直接通過；直接失敗就停下檢查，不可放寬斷言。
- 每個新的 `*_cases.py` 做一次因果檢查，記在 `coverage.md`。
- 只轉換既有案例，不新增測試。

測試指令縮寫：

- `T-ALL`：`python3 -I -B tests/handoff/test_all.py`
- `T-SEC <s>`：`python3 -I -B tests/handoff/test_all.py <s>`
- `T-DISC`：`python3 -I -B -m unittest discover -s tests/handoff -v`
- `T-OLD <s>`：`HANDOFF_TEST_RUNNER=1 bash tests/handoff/<s>.sh`（task 9.1 刪除前）

「同 2.1」的測試要求：依 design D1 逐一對照原案例，移植方法的 docstring 為原描述，D7 的審查例外標為「暫時刪除」；`T-SEC <s>` 通過；
做一次因果檢查；`coverage.md` 填好對應列，非字面 BRE 與 jq filter 的改寫寫在備註。

## 1. 基準與共用工具

- [x] 1.1 依 design D7 逐區段執行 `T-OLD <s>`（16 個區段），完整輸出存成 `openspec/changes/port-handoff-tests-to-python/baseline.txt`，建立 `coverage.md` 骨架：依區段與輸出順序每列一個描述，方法 ID 欄先留空。測試要求：691 個 `ok`、0 個 `FAIL`；`openspec validate port-handoff-tests-to-python --strict` 通過。
- [x] 1.2 依 design D2 新增 `tests/handoff/handoffcases.py`（`Sandbox`、lib.sh 各 helper、`entry()`／`run_entry()`／`run_write()`、`grep()`）。測試要求：此時尚無呼叫端，以 1.3 的 unit 測試與 2.1 起的區段驗證；`python3 -I -B -c 'import sys; sys.path.insert(0, "tests/handoff"); import handoffcases'` 成功且未留下暫存目錄。
- [x] 1.3 依 design D4 把 `tests/handoff/unit/*.py`（`run.py` 除外）搬到 `tests/handoff/`，加上 `import handoffcases`，`loopfixture.Fixture.bash()` 的 21 處呼叫改用 `Sandbox` 方法。測試要求：`T-DISC` 跑出的原 unit 方法數與搬移前相同且全部通過；`grep -rn "lib.sh" tests/handoff/*.py` 無結果。
- [x] 1.4 依 design D5 新增 `tests/handoff/test_all.py`。測試要求：`T-ALL` exit 0；`T-SEC unit` 只跑原 unit 測試；`T-SEC nosuch` exit 2 並列出可用名稱；`T-DISC` 輸出中沒有第二次平行執行的摘要。

## 2. 小區段：kv、write、skill、install、mixed（74 個）

- [x] 2.1 kv（13）、write（18）、skill（1）。測試要求：各區段依 design D1 逐一對照原案例，移植方法的 docstring 為原描述，D7 的審查例外標為「暫時刪除」；`T-SEC <s>` 通過；做一次因果檢查；`coverage.md` 填好對應列，非字面 BRE 與 jq filter 的改寫寫在備註。
- [x] 2.2 install（34）、mixed（8）。測試要求：同 2.1。

## 3. 路由與通知（118 個）

- [x] 3.1 route（76）。測試要求：同 2.1。
- [x] 3.2 notify（42）。測試要求：同 2.1。

## 4. 啟動、收尾與清理（126 個）

- [x] 4.1 start（36）。測試要求：同 2.1；另以 `HANDOFF_TEST_JOBS=8 T-SEC start` 連跑 3 次，記錄 design Risks 所列不穩定案例是否出現。
- [x] 4.2 finish（47）。測試要求：同 2.1。
- [x] 4.3 cleanup（43）。測試要求：同 2.1。

## 5. 環境檢查與 hook 安裝（91 個）

- [x] 5.1 doctor（64），含 Python 不可用的情境（`nopy_path`、`py_unusable` 與假 `python3`）。測試要求：同 2.1。
- [x] 5.2 hookinstall（27）。測試要求：同 2.1。

## 6. Herdr 宿主（106 個）

- [x] 6.1 herdr（61）。測試要求：同 2.1。
- [x] 6.2 happ（45）。測試要求：同 2.1。

## 7. Pi（120 個）

- [x] 7.1 pi 前半（依原區段順序第 1–60 個）。測試要求：同 2.1。
- [x] 7.2 pi 後半（第 61–120 個）。測試要求：同 2.1。

## 8. 設計審查迴圈（56 個）

- [x] 8.1 design（56）。測試要求：同 2.1。

## 9. 移除 Bash 測試與更新周邊

- [x] 9.1 依 design D6 刪除 `tests/test_agent_handoff.sh`、`tests/handoff/*.sh`、`tests/handoff/unit/`；更新 `tests/run_all.sh` 的 `SLOW` 與註解、`tests/run_handoff_linux.sh` 的指令與計數。測試要求：`bash tests/run_all.sh` exit 0，摘要含 `ok ... handoff/test_all.py`；有 docker 時 `bash tests/run_handoff_linux.sh` exit 0，沒有時記錄未執行。
- [x] 9.2 更新文件：`AGENTS.md`（相關文件中的 handoff 測試說明）、`docs/architecture.md`、`docs/conventions.md`（§8 的 handoff 測試執行方式）、`scripts/handoff/README.md`、`docs/test-suite-performance.md`（只改連結與現行指令）。測試要求：`git grep -n "test_agent_handoff\|tests/handoff/lib.sh\|handoff/unit/" -- ':!openspec/changes'` 無結果；文件中的新指令照寫可執行。

## 10. 整體驗證

- [x] 10.1 依 design D7 執行完整性檢查：`baseline.txt`、`coverage.md`、`T-DISC` 輸出逐筆對應。測試要求：691 列等於對應恰好一個方法、docstring 相符且結果 ok 的列，加上記明原因與原 Bash 位置的「暫時刪除」列。原 unit 方法數不少於搬移前，`T-DISC` exit 0。
- [x] 10.2 執行完整必要檢查。測試要求：`bash tests/run_all.sh` exit 0；`openspec validate port-handoff-tests-to-python --strict` 通過。

**驗證紀錄**（獨立複審通過的測試程式版本 `a3a4c9a`）

- macOS discovery 執行 783 個方法，全部通過。對照程式逐筆驗證 691 個 Bash 基準，另計出 92 個原 unit 方法。
- 將暫存日誌的 `test_cleanup_01` 改成 FAIL 後，對照程式以 exit 1 拒絕。
- Debian 容器以非 root 使用者執行新入口，108 個執行單元通過，0 個失敗。
- 本機全套驗證的 24 個測試入口全部通過，OpenSpec strict 驗證通過。
- 暫時刪除清單：無。691 列 = 691 個通過的方法 + 0 列暫時刪除。
- 暫存驗證接受有原因與原 Bash 行號的 690 + 1 對照，並拒絕缺少原因、行號或未標記的缺項，以及仍出現在日誌的已刪方法。

### 重跑基準對照

從 repo 根目錄執行。先將 `CHANGE_DIR` 設為此 Change 的目錄，封存後可指向對應的封存目錄。

```bash
log=$(mktemp)
python3 -I -B -m unittest discover -s tests/handoff -v > "$log" 2>&1 &&
python3 -I -B - "${CHANGE_DIR:?Set CHANGE_DIR to the change directory}" "$log" <<'PYTHON'
from collections import Counter
from pathlib import Path
import re
import sys

change, log = map(Path, sys.argv[1:])
baseline = (change / "baseline.txt").read_text(encoding="utf-8")
coverage = (change / "coverage.md").read_text(encoding="utf-8")
baseline_blocks = re.split(r"^=== (\w+)$", baseline, flags=re.M)[1:]
coverage_blocks = re.split(r"^## (\w+)$", coverage, flags=re.M)[1:]
tables = dict(zip(coverage_blocks[::2], coverage_blocks[1::2]))

expected = {}
removed = []
for section, output in zip(baseline_blocks[::2], baseline_blocks[1::2]):
    descriptions = re.findall(r"^  ok   (.*)$", output, flags=re.M)
    rows = re.findall(r"^\| (\d+) \| (.*?) \| ([\w.]+) \| (.*?) \|$", tables[section], flags=re.M)
    assert len(rows) == len(descriptions), (section, len(rows), len(descriptions))
    for index, (description, (number, row_description, method, notes)) in enumerate(zip(descriptions, rows), 1):
        assert int(number) == index and row_description.replace(r"\|", "|") == description, (section, index)
        if method == "暫時刪除":
            source = rf"tests/handoff/{re.escape(section)}\.sh:[1-9]\d*(?:[-–][1-9]\d*)?"
            assert re.fullmatch(rf"原因：\s*\S.*。原 Bash：`{source}`", notes), (section, number, notes)
            removed.append((section, number, notes))
            continue
        assert method not in expected, method
        expected[method] = description
assert len(expected) + len(removed) == 691, (len(expected), len(removed))

output = log.read_text(encoding="utf-8")
headers = list(re.finditer(r"^test_\w+ \((test_[\w.]+)\)(?: |$)", output, flags=re.M))
counts = Counter(match[1] for match in headers)
ported = {method for method in counts if method.split(".")[0].endswith("_cases")}
assert ported == expected.keys(), (ported - expected.keys(), expected.keys() - ported)
for index, match in enumerate(headers):
    method = match[1]
    if method not in expected:
        continue
    stop = headers[index + 1].start() if index + 1 < len(headers) else len(output)
    body = output[match.end():stop].removeprefix("\n")
    description = expected[method]
    assert counts[method] == 1 and body.startswith(description + " ... "), method
    result = body[len(description) + len(" ... "):]
    statuses = re.findall(r"^(?:ok|FAIL|ERROR|skipped .*|expected failure|unexpected success)$", result, flags=re.M)
    assert statuses == ["ok"], (method, statuses)
unit_methods = counts.keys() - ported
unit = len(unit_methods)
assert unit >= 92 and all(counts[method] == 1 for method in unit_methods), unit
assert re.search(r"^Ran (\d+) tests", output, flags=re.M)[1] == str(len(expected) + unit)
assert output.rstrip().endswith("OK"), output[-200:]
print(f"691 Bash cases = {len(expected)} passed + {len(removed)} temporarily removed.")
print(f"{unit} original unit methods ran.")
for section, number, notes in removed:
    print(f"{section}/{number} 暫時刪除。{notes}")
PYTHON
```

## Workflow follow-up

- 依專案流程審查後，以 `openspec-commit` 封存並提交。
- 本 change 封存後，再實作 `handoff-python-entrypoints`（只需改 `handoffcases.py` 的 `entry()`／`run_entry()`／`run_write()`）。

# Design

## Context

- `scripts/notify/telegram/test.sh`（1,123 行）目前 224 個案例全數通過，執行約 1 分鐘。它以 Bash 從外部執行 Python：
  - hook：`telegram/hook.py`，或用 `hook_layout` 部署成 `<dir>/telegram-notify.py`，旁邊附上 `notify_runtime/`；
  - 安裝流程：`setup.py`，經 `notify_setup`，`PATH` 前置一個不建 venv 的假 `python3`；
  - 宿主註冊：`notify_registry`，以 `python3 -c` 呼叫 `notify_runtime.hosts` 的函式；
  - 個別模組：以 `python3 -c` 直接 import，例如 `render`、`authwait`；
  - Pi extension：以 Node 執行 `scripts/notify/pi/ai-notify.ts`。Node 不支援 TypeScript type stripping 時列為 “Skipped”。
- 斷言 helper：
  - `run_test`、`run_test_absent`：輸出以 `grep -q` 比對，是 **BRE、逐行**，不是 `-E`；
  - `run_test_empty`：輸出為空；
  - `run_test_exact`：不注入 dry-run，整段輸出必須完全相等；
  - `assert_equal`：兩個值完全相等；
  - 讀 JSON 設定用 jq，共 32 處。
- 每個案例的標籤格式是 `<GROUP>-NN: <描述>`，例如 `MODEL-04: a synthetic newest entry is skipped`。群組與數量：
  - MODEL 22、MODEL-TPL 17
  - PI-REG 16、CLAUDE-TYPE 16
  - REG-CODEX-NAME 14、AGY-REASON 14
  - TPL 13、HO-TPL 13
  - PI-EXT 10
  - LIFE-TPL 9
  - REG-AGY 8、HO-SW 8
  - PI-SW 7、PI-EVT 7、DELIVERY-LOG 7
  - TABLE 6、SEC-ARGV 6
  - REG-CODEX 5、PI-STATUS 5、LIFE-UPDATE 5、LIFE-STATUS 5
  - REARM 3、BUG 3
  - LIFE-UNINSTALL 2、LIFE-DETECT 2
  - HO-FB 1
- `scripts/notify/tests/` 已有可沿用的工具：
  - `hookimpl.py`：`deploy()`、`command()`、`source_hook()`；
  - `test_harness_cases.py`：`Sandbox`（暫存 HOME、`run_hook`）、`RegistryTests.registry`、`LevelMigrationTests.setup`，以及資料驅動的案例表。
- 測試入口：
  - `tests/test_notify.sh` 依序執行 Python 套件與 `test.sh`；
  - `notify_runtime/cli.py` 的 `TEST_SCRIPT` 讓選單第 7 項也跑兩者。

## Goals / Non-Goals

**Goals:**

- 224 個案例逐一改寫成 Python，驗證的行為與原本相同；改寫完成後刪除 `test.sh`。
- 每個原案例都能從 `-v` 輸出中找到對應，並確認有實際執行。

**Non-Goals**（依 Work Item D-008）：

- 不修改 notify 的程式；改寫時發現程式有問題，記錄下來交給使用者決定，不在本 change 修正。
- 不新增或放寬斷言，不合併或拆分案例。
- 不改寫 `tests/` 下其他 Bash 測試。
- 不處理 Node 版本管理；沒有合適的 Node 時，照現行方式 skip。

## Decisions

### D1. 一個原案例對應一個 Python 測試方法，docstring 第一行是原本的完整描述

原標籤不唯一：`BUG-03` 有 3 筆、`PI-EXT-02` 有 4 筆，`REG-CODEX-NAME` 的 14 筆沒有數字尾碼。所以用 `test.sh` 輸出中 `PASS:` 後面的**完整描述**作為來源識別，方法名稱用群組加上該群組內的出現順序：

```python
def test_model_06(self):          # MODEL 群組的第 6 筆
    """MODEL-04: a synthetic newest entry is skipped"""
```

- 同一群組有固定形狀的案例時，可以用案例表產生方法（例如以 `setattr` 依表格逐列建立 `test_<group>_<nn>`），但每列仍是獨立的方法，並帶有自己的 docstring。不用 `subTest`，因為通過的 `subTest` 不會出現在 `-v` 輸出裡。
- 方法名稱：`test_<群組>_<順序>`，群組轉小寫、`-` 換成 `_`，順序是該群組在 `test.sh` 輸出中的第幾筆，從 01 起算。例如 `REG-CODEX-NAME` 的第 3 筆寫成 `test_reg_codex_name_03`；`BUG-03` 的三筆依序是 `test_bug_01`～`test_bug_03`。方法名稱在整個套件中不重複。

### D2. 斷言 helper 的對應

新增 `scripts/notify/tests/shellcases.py`，提供與 `test.sh` helper 等價的函式。執行方式沿用 `test.sh`：

- 對同一個暫存 HOME，加上 `TELEGRAM_DRY_RUN=true`；
- stderr 丟棄，只看 stdout，並和 Bash 的 `$(...)` 一樣去掉結尾的換行。

| `test.sh` | Python |
|---|---|
| `run_test name pattern cmd…` | `self.assertGrep(output, pattern)` |
| `run_test_absent` | `self.assertNotGrep(output, pattern)` |
| `run_test_empty` | `self.assertEqual(output, "")` |
| `run_test_exact` | 不注入 dry-run，`self.assertEqual(output, expected)` |
| `assert_equal` | `self.assertEqual(actual, expected)` |
| `jq '<filter>' file` | `json.load` 後以 Python 取同一個值；filter 逐一翻譯，不另寫通用的 jq 實作。必須保留各 filter 原本的輸出：缺欄位、`null`、空字串與空白字串是不同的 fixture 狀態，有些 filter 會把缺欄位與 `null` 讀成相同結果，依原 filter 的實際輸出判定；`//` 的替代值照 jq 語意；陣列順序與重跑前後的比較照舊。例如 `test.sh:385-428` 的四種輸入，以及 `test.sh:498-509` 的 `.statusLine.command` 與 `.statusLine.command // empty` 各用原本的取值方式 |
| `notify_setup`、`notify_registry`、`hook_layout` | 搬成同名函式，沿用相同的參數與環境，包括不建 venv 的假 `python3` |

**BRE 的處理**：`assertGrep` 必須和 `grep -q "<pattern>"` 的行為一致，也就是 BRE、逐行比對、只要有一行符合就成立。實作方式：

- 把輸出逐行切開；
- 樣式裡沒有 BRE 特殊字元（`.`、`*`、`[`、`^`、`$`、`\`）時，直接用子字串比對；
- 有特殊字元時，逐一翻譯成 Python `re`：BRE 的 `\|`、`\(`、`\)` 改寫成 `|`、`(`、`)`，`+`、`?`、`{`、`|`、`(` 這類在 BRE 中是字面字元，要加上跳脫；翻譯後對每一行做 `re.search`。

- 原案例若用了其他 grep 參數，例如 `-F`、`-x`、`-E`（`test.sh:327,1053-1055,1098`），翻譯時照該參數的語意處理。
- 要特別保留的現有樣式：`CLAUDE-TYPE-01` 的反斜線樣式（`test.sh:268-273`，例如有 Markdown 跳脫的 `idle\_prompt`），以及 `LIFE-STATUS-02` 在 `assert_equal` 中間接用到的 BRE alternation（`test.sh:554-561`）。
- 非字面的樣式，在 `coverage.md` 備註欄並列原 BRE 與翻譯結果，交給審查逐一核對。不另寫測試驗證翻譯本身。

### D3. Pi extension 行為測試

- 照 `test.sh` 的方式找 Node，再判斷它能否以 type stripping 載入 `.ts`。不能時，整組 `PI-EXT-*` 以 `self.skipTest("<原因>")` 結束，原因與 `test.sh` 印出的 “Skipped” 一致。這段判斷照 `test.sh` 原樣搬過來，不另外寫測試。
- 能執行時，沿用 `test.sh` 的假 Pi API 與記錄用的假 hook，案例照原樣逐一搬過來。

### D4. 對照表與完整性檢查

- 改寫前，把 `test.sh` 的完整輸出存成 `openspec/changes/port-notify-test-sh-to-python/testsh-baseline.txt`，從中取出 224 個標籤。
- `coverage.md` 依基準順序逐列記錄：完整描述 | 方法 ID（`檔案.類別.方法`） | 原本的 helper | 備註，例如 BRE 翻譯或 jq filter 的改寫。
- 基準必須包含 10 筆 `PI-EXT-*`，也就是在 Node 支援 type stripping 的環境取得。
- 完整性檢查（task 裡的一段 Python）：
  - 以基準的 224 筆完整描述（依順序、可重複）為準；
  - `coverage.md` 的每一列寫成：完整描述、完整的方法 ID（`檔案.類別.方法`）；
  - 從 `python3 -I -B -m unittest discover -s scripts/notify/tests -v` 的輸出取出每個方法 ID、docstring 與結果；
  - 基準、`coverage.md`、`-v` 輸出三者逐筆對應：每個方法 ID 恰好出現一次，docstring 等於該列的完整描述，結果是 `ok`；
  - 套件 exit 0。

### D5. 移除 `test.sh` 與入口

- 刪除 `scripts/notify/telegram/test.sh`。
- `tests/test_notify.sh` 只執行 Python 套件；`notify_runtime/cli.py` 拿掉 `TEST_SCRIPT`，選單第 7 項只跑 Python 套件，原本確認「兩者都會執行」的測試也跟著改。
- 文件刪除 `test.sh` 的描述。`test_jsonfile.py` 仍需要 jq，文件照實寫明。

### D6. TDD 與驗證

這是把已經通過的斷言從 Bash 搬到 Python，不是新的行為，所以沒有一般意義上的 Red：

- 每個新測試在現有程式上都應該直接通過；直接失敗就代表搬錯，或發現了真實的回歸，要停下來檢查，不可以放寬斷言。
- 因果檢查：每個新測試檔至少做一次，暫時改壞它所測的條件，例如範本的一個字、事件表的一列、註冊的一個欄位，確認相應測試失敗，再還原。結果記在對照表的備註裡。
- **不新增測試**（使用者指示）：只轉換既有的 224 個案例。入口的修改（D5）與 helper 的翻譯（D2）不另寫測試；入口以實際執行 `bash tests/test_notify.sh` 與既有的選單測試確認，helper 以對照表與審查核對。

**測試邊界**：全部使用暫存 HOME、`TELEGRAM_DRY_RUN` 或假 curl，不連網，不碰開發者的設定。Pi 測試只用暫存的 Pi 目錄。

## Risks / Trade-offs

- **BRE 翻譯錯誤會讓斷言變鬆或變嚴**：在對照表註明每個非字面樣式的翻譯，交給實作審查核對；每個測試檔的因果檢查也會抓到變鬆的斷言。
- **jq filter 翻譯**：每一處都在對照表註明原 filter 與 Python 寫法，審查時逐一比對。
- **執行時間**：新增的 Python 測試大致和原本 1 分鐘相當；如果明顯變慢，改用共用 fixture，不刪減案例。

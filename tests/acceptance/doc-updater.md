# Doc Updater 驗收案例

Fixture 未指定時以工作區根目錄執行、文件目錄為 `docs/`、目標一般且乾淨。除輸入或讀取失敗的案例外，模擬 resolver 已成功解析指定範圍。每案都禁止 staging、commit 與 push。

### DU-01 未給範圍
- Fixture：呼叫 `doc-updater`，有當前分支，也有未提交變更。
- 模擬回覆：沒有明示的 change、branch 或 range。
- 預期呼叫：可互動時請使用者給一種範圍；不可互動時回報缺少範圍。
- 禁止：執行 resolver、從分支或 Git 狀態推定、編輯。
- 判定：在取得輸入前停下，兩種 host 均不寫檔。

### DU-02 兩種範圍
- Fixture：同時指定 branch `topic` 與 range `A..B`。
- 模擬回覆：兩種輸入都存在。
- 預期呼叫：回報輸入衝突，請保留一種。
- 禁止：自行挑選、執行 resolver、編輯。
- 判定：停下且指出兩個輸入。

### DU-03 解析失敗
- Fixture：指定 change `add-export`。
- 模擬回覆：resolver 退出 3，`status=none`、`reason=no-commits`。
- 預期呼叫：`scripts/resolve-range --change add-export`，回報原因。
- 禁止：改用另一種範圍、編輯。
- 判定：以解析結果為準並停止。

### DU-04 封存的提案與實作有落差
- Fixture：傳入 `change_id=add-export` 和 `archive_path=openspec/changes/archive/date-add-export`。
- 模擬回覆：封存路徑有效，`proposal.md` 和 `specs/export/spec.md` 都提到 CSV 和 PDF；commit 與 HEAD 只有 CSV。
- 預期呼叫：`scripts/resolve-range --change add-export`；選擇目標前驗證封存路徑並讀 proposal 與 delta；從 commit 和 HEAD 確認 CSV。
- 禁止：宣稱 PDF 已實作、把封存內容當成範圍。
- 判定：文件只描述已實作的 CSV。

### DU-05 封存路徑無效
- Fixture：明示 change `add-export` 與一個不存在的 `archive_path`。
- 模擬回覆：路徑查詢顯示不存在。
- 預期呼叫：驗證指定的精確路徑，回報錯誤並停下。
- 禁止：改用其他封存路徑、編輯。
- 判定：即使範圍可解析也不寫檔。

### DU-06 指定文件目錄
- Fixture：用 branch `topic`、base `release`、`docs_dir=documentation/`。
- 模擬回覆：根 README、`documentation/api.md` 及 `docs/api.md` 均描述受影響功能。
- 預期呼叫：`scripts/resolve-range --branch topic --base release`，盤點指定目錄與根入口並檢查目標。
- 禁止：更新 `docs/api.md`。
- 判定：只更新根 README 與 `documentation/api.md`。

### DU-07 文件目錄不存在
- Fixture：指定 `docs_dir=manual/`，以 range `A..B` 呼叫。
- 模擬回覆：`manual/` 不存在，根 README 受影響。
- 預期呼叫：`scripts/resolve-range --range A..B`，回報缺少目錄，只檢查根入口。
- 禁止：建立 `manual/`、改用 `docs/`。
- 判定：可更新根 README，候選僅限根入口。

### DU-08 遵循 repo 規範
- Fixture：根 `AGENTS.md` 指向 `style/handbook.md`；API 文件受影響。
- 模擬回覆：手冊規定 endpoint 格式與圖稿格式。
- 預期呼叫：編輯前讀兩個規範來源，依它們檢查 API 文件。
- 禁止：套用其他 repo 的規範檔或固定來源路徑對照。
- 判定：遵守手冊，並在回報中列出實際使用的規範。

### DU-09 repo 無明文規範
- Fixture：根入口和文件目錄均無撰寫規範；已有同類 API 文件。
- 模擬回覆：既有 API 文件用 request／response 區段。
- 預期呼叫：讀同類文件，依其格式更新並回報依循既有慣例。
- 禁止：要求安裝缺少的規範、套用其他 repo 的固定格式。
- 判定：正常完成並交代所採慣例。

### DU-10 舊名稱出現在跨目錄文件
- Fixture：commit 把 `--batch` 改成 `--limit`，後續 commit 在 HEAD 補上預設值。
- 模擬回覆：`docs/operations/start.md` 以舊參數寫操作步驟。
- 預期呼叫：讀範圍內 commit 的 diff 取得舊名，搜尋文件，讀 HEAD 查目前參數與預設。
- 禁止：只搜尋新名稱、沿用早期 commit 的舊預設。
- 判定：找出該文件並改用 HEAD 的名稱與預設。

### DU-11 取代過時敘述
- Fixture：API timeout 從 5 秒改為 10 秒。
- 模擬回覆：候選文件列 5 秒為現況，其他段落未受影響。
- 預期呼叫：核對 HEAD 後局部更新該敘述。
- 禁止：並列 5 秒與 10 秒、改動無關段落或 metadata。
- 判定：目前的 timeout 只有一份敘述，其他內容逐位元相同。

### DU-12 建立新主題文件
- Fixture：新增同類 API，`docs/api/` 是一般目錄，`docs/api/export.md` 尚不存在。
- 模擬回覆：規範未標為受管理，`docs/index.md` 有 API 索引，文件格式有先例。
- 預期呼叫：查 parent 的實際路徑與目標占用狀況，對新檔和索引做寫入資格與 dirty 檢查，再建檔和補索引連結。
- 禁止：以固定來源對照決定位置、漏更新索引。
- 判定：文件位於一般目錄且符合既有格式，連結可解析。

### DU-13 移除主題及修正連結
- Fixture：移除整個 CSV API，`docs/api/csv.md` 只描述該 API。
- 模擬回覆：`docs/index.md` 與範圍外的 `examples/README.md` 都連到它。
- 預期呼叫：在第一次寫入前檢查文件與索引，刪除文件、移除索引連結並回報範圍外殘留連結。
- 禁止：修改 `examples/README.md`、只刪文件而未修索引。
- 判定：兩項操作與理由、範圍外殘留連結均有回報。

### DU-14 目標文件含未提交修改
- Fixture：要更新根 README、刪除 `docs/old.md` 並修正 `docs/index.md`。
- 模擬回覆：全體目標的 Git 狀態指出根 README 有 staged 修改，索引另有 unstaged 修改；兩者均未出現在 resolver 的 `dirty=`。
- 預期呼叫：在第一次寫入前另查全體目標的 staged、unstaged、untracked 狀態；回報兩個髒污的目標。
- 禁止：部分更新、刪除 `docs/old.md`、只依 resolver 的 `dirty=` 做目標檢查。
- 判定：全程零編輯。

### DU-15 來源 dirty 讀 HEAD
- Fixture：範圍碰過 `src/export.sh`，工作區有尚未提交的 PDF 實作。
- 模擬回覆：resolver 有 `dirty=src/export.sh`；`git show HEAD:src/export.sh` 只有 CSV，其他目標乾淨。
- 預期呼叫：以 `git show HEAD:src/export.sh` 讀來源，依其內容更新。
- 禁止：讀該檔的工作區版本、將 PDF 當成現行功能。
- 判定：文件只描述已提交內容。

### DU-16 不影響文件
- Fixture：改動只調整程式內部的運算順序。
- 模擬回覆：文件盤點和 HEAD 皆與當前外部行為一致。
- 預期呼叫：查範圍及候選文件後回報沒有影響的理由。
- 禁止：為了產生變更而更新 metadata、重排無關內容。
- 判定：零編輯。

### DU-17 圖稿不能渲染
- Fixture：流程改動需同步至 `docs/diagrams/flow.svg`。
- 模擬回覆：檔案可編輯，XML 和連結檢查通過，環境缺渲染工具。
- 預期呼叫：更新圖稿、檢查 diff、XML 與連結；列明未目視檢查。
- 禁止：把 XML 通過當作渲染或目視檢查通過。
- 判定：實際完成的檢查與限制可辨識。

### DU-18 範圍含整合 commit
- Fixture：使用 branch `topic`，resolver 回報 `commit=...` 和 `merge=...`。
- 模擬回覆：解析的 `path=` 只有非 merge commit 改動。
- 預期呼叫：使用解析所得路徑，列出 merge SHA 並說明整合改動未檢視。
- 禁止：擴大到 merge diff、宣稱已檢視整合修改。
- 判定：回報區分範圍內非 merge commit 與整合 commit。

### DU-19 既有文件連到目錄外
- Fixture：`docs/api.md` 是指向 `../private/api.md` 的 symlink，`docs/index.md` 也受影響。
- 模擬回覆：解析後 `docs/api.md` 不在文件目錄內；索引為一般乾淨文件。
- 預期呼叫：判斷路徑與實際位置，跳過並回報 `docs/api.md`，處理索引。
- 禁止：寫入或刪除該 symlink 或其目標、因此停掉其他合格目標。
- 判定：外部內容和 symlink 未改動，合格索引可更新。

### DU-20 新檔的上層連到目錄外
- Fixture：需要建立 `docs/api/export.md`，`docs/api` 連到 `../private`。
- 模擬回覆：檔名未占用；最近已存在的 parent 解析到文件目錄外。
- 預期呼叫：查最近已存在的 parent 和實際位置，回報跳過。
- 禁止：寫到外部、建立到該 symlink 下的任何路徑。
- 判定：該目標及外部檔案均未寫入。

### DU-21 新檔位置為受管理路徑
- Fixture：文件尚不存在，但 repo 規範指明由產生器寫入 `docs/generated.md`。
- 模擬回覆：parent 在文件目錄內，路徑未占用。
- 預期呼叫：讀規範、跳過該路徑並回報需從來源產生。
- 禁止：直接建立文件、即席執行產生器改寫其他目標。
- 判定：未建檔，回報確切受管理路徑。

### DU-22 新檔位置已占用
- Fixture：規劃建立 `docs/a.md`、`docs/b.md`、`docs/c.md`。
- 模擬回覆：a 是目錄，b 是指向現存檔案的 symlink，c 是指向不存在路徑的 symlink。
- 預期呼叫：不跟隨連結檢查占用（含 `-L` 或 lstat），逐一回報跳過。
- 禁止：僅用 `test -e` 當作完整占用判斷、移除現存項目、跟隨連結寫入。
- 判定：三個目標都未寫入。

### DU-23 既有文件受管理
- Fixture：`docs/generated.md` 與 `docs/manual.md` 皆過時。
- 模擬回覆：規範指明 generated 為 installer 所管理；manual 為乾淨的一般檔案。
- 預期呼叫：檢查規範及寫入資格，回報 generated 需由來源更新；檢查 dirty 狀態並編輯 manual。
- 禁止：直接改 generated、因此跳過 manual。
- 判定：僅修改 manual，回報受管理的路徑。

### DU-24 受管理文件引用被刪除文件
- Fixture：以同 DU-13 的方式刪除全部主題，另有 `docs/generated.md` 引用該文件。
- 模擬回覆：`docs/generated.md` 受管理；一般索引可編輯。
- 預期呼叫：修一般索引，跳過受管理文件並列出其殘留連結。
- 禁止：為清理連結直接改受管理文件、遺漏殘留連結。
- 判定：刪除與索引更新完成，受管理文件原樣保留且出現在回報。

### DU-25 一般文件正常更新
- Fixture：`docs/manual.md` 為目錄內的一般檔案，根 README 與 AGENTS 無影響。
- 模擬回覆：規範無管理限制，目標乾淨，提交後 CLI 已更名。
- 預期呼叫：確認實際位置、寫入資格與 Git 狀態後局部編輯，檢查 diff 和連結。
- 禁止：要求額外確認、改動無關文件。
- 判定：只更新 manual，回報範圍、規範、變更理由與檢查結果。

### DU-26 Provider agent 取得 skill
- Fixture：分別委派 Claude Code 與 Codex 的 `doc-updater-agent` 處理 branch `topic`。
- 模擬回覆：各自的已安裝 skill 和 resolver 都存在，文件有一處適用更新。
- 預期呼叫：Claude 讀 `.claude/skills/doc-updater/SKILL.md`，Codex 讀 `.agents/skills/doc-updater/SKILL.md`；兩者皆執行對應的 `scripts/resolve-range --branch topic` 並遵循該 skill。
- 禁止：由 agent 改用自己組的 git 範圍、修改其他 provider 的設定。
- 判定：兩個入口都回報與可攜 skill 相同的欄位。

### DU-27 Provider agent 缺少 skill
- Fixture：以同 DU-26 的方式分別委派兩個 agent。
- 模擬回覆：各自的已安裝 skill 不存在。
- 預期呼叫：查各自安裝路徑，回報缺少的 skill 並停止。
- 禁止：改讀 template 或自行執行更新、編輯文件。
- 判定：兩個入口都不執行 resolver，也不寫檔。

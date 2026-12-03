"""Deploy notification hook files and manage the on-demand Codex checker."""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import stat
from subprocess import DEVNULL, PIPE
import sys

from . import NotifyError, proc
from .config import Config


SOURCE = Path(__file__).resolve().parents[1]
DEPLOYED_FILES = {
    "telegram/hook.sh": "hooks/telegram-notify.sh",
    "lib/config.sh": "lib/config.sh",
    "lib/template.sh": "lib/template.sh",
    "lib/authorization.sh": "lib/authorization.sh",
    "telegram/events.tsv": "hooks/events.tsv",
}
RUNTIME = Path("runtime/codex-wait")
CHECKER = Path("hooks/codex-wait.py")
REQUIREMENTS = Path("hooks/codex-wait-requirements.txt")
DISABLED = Path("state/codex-disabled")
CHECK_IMPORTS = "import websocket, fcntl"
CHECK_VERSION = CHECK_IMPORTS + '; assert websocket.__version__ == "1.9.0"'


def _copy_with_umask(source: Path, destination: Path, mask: int) -> None:
    existed = destination.exists()
    shutil.copyfile(source, destination)
    if not existed:
        destination.chmod(stat.S_IMODE(source.stat().st_mode) & ~mask)


def _remove_tree(path: Path) -> None:
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
    else:
        path.unlink(missing_ok=True)


def deploy_notify_files(root: Path | None = None) -> None:
    root = root or Path.home() / ".config/ai-notify"
    (root / "hooks").mkdir(parents=True, exist_ok=True)
    (root / "lib").mkdir(exist_ok=True)
    mask = os.umask(0o777)
    os.umask(mask)

    for source_name, destination_name in DEPLOYED_FILES.items():
        _copy_with_umask(SOURCE / source_name, root / destination_name, mask)

    templates = root / "hooks/templates"
    _remove_tree(templates)
    shutil.copytree(SOURCE / "telegram/templates", templates, symlinks=True,
                    copy_function=lambda src, dst: _copy_with_umask(Path(src), Path(dst), mask))
    # copytree preserves directory modes; cp -R also applied the process umask.
    for directory in [*templates.rglob("*"), templates]:
        if directory.is_dir() and not directory.is_symlink():
            directory.chmod(stat.S_IMODE(directory.stat().st_mode) & ~mask)

    _copy_with_umask(SOURCE / "codex/wait.py", root / CHECKER, mask)
    _copy_with_umask(SOURCE / "codex/requirements.txt", root / REQUIREMENTS, mask)
    hook = root / "hooks/telegram-notify.sh"
    hook.chmod(stat.S_IMODE(hook.stat().st_mode) | (0o111 & ~mask))
    (root / DISABLED).unlink(missing_ok=True)


def codex_inspection_selected(config: Config, level: str) -> bool:
    return any(config.category_value(key, level) == "true"
               for key in ("NOTIFY_AUTHORIZATION", "NOTIFY_USER_INPUT"))


def _quiet_ok(args: list[str | Path]) -> bool:
    try:
        return proc.run(args, stdout=DEVNULL, stderr=DEVNULL).returncode == 0
    except NotifyError:
        return False


def ensure_codex_runtime(config: Config, level: str) -> bool:
    if not codex_inspection_selected(config, level):
        return True
    root = config.path.parent
    runtime = root / RUNTIME
    python = runtime / "bin/python3"
    if os.access(python, os.X_OK) and _quiet_ok([python, "-c", CHECK_VERSION]):
        return True

    print("  ℹ 安裝 Codex 按需檢查依賴：專用 Python 環境與 websocket-client；不安裝常駐服務。")
    if not proc.which("python3"):
        print("  ⚠ 缺少 Python 3；新等待通知目前不可用，既有通知不受影響。", file=sys.stderr)
        return False
    if not _quiet_ok(["python3", "-m", "venv", runtime]):
        print("  ⚠ 無法建立專用 Python 環境；新等待通知目前不可用。", file=sys.stderr)
        return False
    if not _quiet_ok([python, "-m", "pip", "install", "--disable-pip-version-check",
                      "-r", root / REQUIREMENTS]) or not _quiet_ok([python, "-c", CHECK_VERSION]):
        print("  ⚠ Codex 檢查依賴安裝失敗；可用 fix-hooks 重試，既有通知不受影響。", file=sys.stderr)
        return False
    print("  ✓ Codex 按需檢查依賴已就緒。")
    return True


def show_codex_wait_status(config: Config, level: str) -> None:
    print("\n── Codex 人工等待通知 ──")
    print("執行方式：hook 觸發、按需啟動；沒有 LaunchAgent 或登入服務。")
    print("範圍：授權等待優先看 daemon 旗標，查不到時改讀 Session 紀錄、只送「Approval Status Unknown」；")
    print("      終端機啟動的 Codex 不在 daemon 中，一律走 Session 紀錄。同步問題需 daemon 能查詢該 Session；")
    print("      非同步題目依成功送出通知；一般文字問句不偵測。")
    if not codex_inspection_selected(config, level):
        print("設定：授權要求與等待回應皆關閉，不會查看 daemon。")
        return
    root = config.path.parent
    checker = root / CHECKER
    if not checker.is_file():
        print("檢查器：未部署；請執行 fix-hooks。")
        return
    python = root / RUNTIME / "bin/python3"
    if not os.access(python, os.X_OK) or not _quiet_ok([python, "-c", CHECK_IMPORTS]):
        print("依賴：未就緒；請執行 fix-hooks。")
        return

    print("檢查器與依賴：已部署；未執行時可能只是尚未收到相關 hook。")
    try:
        result = proc.run([python, checker, "probe"], stdout=PIPE, stderr=DEVNULL)
        probe = json.loads(result.stdout) if result.returncode == 0 else {}
    except (NotifyError, ValueError):
        probe = {}
    if isinstance(probe, dict) and probe.get("available") is True:
        print("daemon：唯讀連線可用。")
    else:
        print("daemon：不可用或協定不支援；授權改讀 Session 紀錄，同步問題無法偵測。")
    print("本機端到端驗收：尚未記錄；設定開啟不代表人工授權／問題 hook 已實測。")
    print("另需在 Codex /hooks 信任並勾選 owned hooks；此處無法讀取該啟用狀態。")


def remove_codex_notify_runtime(root: Path | None = None) -> bool:
    root = root or Path.home() / ".config/ai-notify"
    runtime = root / RUNTIME
    checker = root / CHECKER
    venv_python = runtime / "bin/python3"
    python = venv_python if os.access(venv_python, os.X_OK) else proc.which("python3")
    # The stop marker makes running workers exit before their files are removed.
    if python and checker.is_file() and not _quiet_ok([python, checker, "stop"]):
        print("⚠ 按需檢查器仍在退出中；保留檔案，請稍後重試解除安裝。", file=sys.stderr)
        return False
    checker.unlink(missing_ok=True)
    (root / REQUIREMENTS).unlink(missing_ok=True)
    _remove_tree(runtime)
    (root / DISABLED).unlink(missing_ok=True)
    return True

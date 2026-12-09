"""Deploy notification hook files and manage the on-demand Codex checker."""

from __future__ import annotations

import json
import os
from pathlib import Path
import shlex
import shutil
import stat
import subprocess
from subprocess import DEVNULL, PIPE
import sys

from . import NotifyError, proc
from .config import RETIRED_HANDOFF_KEYS, RETIRED_HANDOFF_TEMPLATES, Config


SOURCE = Path(__file__).resolve().parents[1]
RUNTIME = Path("runtime/codex-wait")
CHECKER = Path("hooks/codex-wait.py")
PACKAGE = Path("hooks/notify_runtime")
PYTHON_HOOK = Path("hooks/telegram-notify.py")
# The previous Bash hook and its library: no longer deployed, removed by remove_transition_files and uninstall.
SHELL_HOOK = Path("hooks/telegram-notify.sh")
LIB = Path("lib")
REQUIREMENTS = Path("hooks/codex-wait-requirements.txt")
DEPLOYED_FILES = {
    "telegram/events.tsv": Path("hooks/events.tsv"),
    "telegram/hook.py": PYTHON_HOOK,
    "codex/wait.py": CHECKER,
    "codex/requirements.txt": REQUIREMENTS,
}
DEPLOYED_TREES = {"telegram/templates": Path("hooks/templates"), "notify_runtime": PACKAGE}
# Everything any deployment has written, including the Bash hook and lib/ that are no longer deployed.
# Uninstall removes them in this order: the entry points last, so a removal that fails part way
# still leaves a runnable hook, which TELEGRAM_ENABLED=false keeps silent.
ALL_DEPLOYED = (LIB, Path("hooks/templates"), Path("hooks/events.tsv"), REQUIREMENTS, CHECKER,
                PACKAGE, SHELL_HOOK, PYTHON_HOOK)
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


def _copy_tree(source: Path, destination: Path, mask: int) -> None:
    _remove_tree(destination)
    shutil.copytree(source, destination, symlinks=True, ignore=shutil.ignore_patterns("__pycache__"),
                    copy_function=lambda src, dst: _copy_with_umask(Path(src), Path(dst), mask))
    # copytree preserves directory modes; cp -R also applied the process umask.
    for directory in [*destination.rglob("*"), destination]:
        if directory.is_dir() and not directory.is_symlink():
            directory.chmod(stat.S_IMODE(directory.stat().st_mode) & ~mask)


def deploy_notify_files(root: Path | None = None) -> None:
    """Deploy the Python hook and confirm that it runs.

    Host settings and the transition files (telegram-notify.sh, lib/) are never touched here;
    callers register hosts after this returns, then call remove_transition_files.
    """
    root = root or Path.home() / ".config/ai-notify"
    (root / "hooks").mkdir(parents=True, exist_ok=True)
    mask = os.umask(0o777)
    os.umask(mask)

    for source_name, destination in DEPLOYED_FILES.items():
        _copy_with_umask(SOURCE / source_name, root / destination, mask)
    for source_name, destination in DEPLOYED_TREES.items():
        _copy_tree(SOURCE / source_name, root / destination, mask)

    try:
        check = proc.run(["python3", "-I", "-B", str(root / PYTHON_HOOK), "--self-check"],
                         capture_output=True, text=True, timeout=30)
        failure = "" if check.returncode == 0 else (check.stderr.strip().splitlines() or ["exit status"])[-1]
    except (NotifyError, subprocess.TimeoutExpired) as error:
        failure = str(error)
    if failure:
        raise NotifyError(f"notification hook self-check failed ({failure}); {root / SHELL_HOOK}, {root / LIB} "
                          "and host settings were left unchanged. Fix the cause and rerun install or fix-hooks.")
    path = root / PYTHON_HOOK
    path.chmod(stat.S_IMODE(path.stat().st_mode) | (0o111 & ~mask))
    (root / DISABLED).unlink(missing_ok=True)
    warn_retired_handoff(root)


def warn_retired_handoff(root: Path) -> None:
    """Warn about handoff switches and user templates whose names were retired; they are left unchanged
    (generalize-handoff-stages D8)."""
    try:
        text = os.fsdecode((root / "config").read_bytes())
    except OSError:
        text = ""
    names = {line.partition("=")[0].strip().removeprefix("export ").strip() for line in text.split("\n") if "=" in line}
    for old, new in RETIRED_HANDOFF_KEYS.items():
        if old in names:
            print(f"  ⚠ {root / 'config'} 的 {old} 已不再使用（不會修改）；請改用 {new}。")
    for old, new in RETIRED_HANDOFF_TEMPLATES.items():
        if (root / "templates" / old).is_file():
            print(f"  ⚠ {root / 'templates' / old} 已不再使用（不會修改）；自訂範本請改名為 {new}。")


def remove_transition_files(root: Path, uses: list[tuple[Path, str]]) -> None:
    """Remove telegram-notify.sh and lib/ when no local setting still runs the shell hook (uses is empty).

    Otherwise keep both and name each setting with what to do.
    """
    shell, lib = root / SHELL_HOOK, root / LIB
    if not any(path.exists() or path.is_symlink() for path in (shell, lib)):
        return
    if uses:
        print(f"\n  ⚠ 以下設定仍使用 telegram-notify.sh 或無法確認，保留 {shell} 與 {lib}：")
        for path, reason in uses:
            print(f"    • {path}：{reason}")
        return
    had_shell = shell.exists() or shell.is_symlink()
    shell.unlink(missing_ok=True)
    _remove_tree(lib)
    print(f"  ✓ Removed the transition files {shell} and {lib}")
    if had_shell:
        print("  ℹ 其他 repo 的 Copilot CLI hooks 若仍使用 telegram-notify.sh，請在該 repo 的目錄內執行：")
        print(f"    python3 {shlex.quote(str(SOURCE / 'telegram/setup.py'))} update copilot-hooks")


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


def remove_codex_notify_runtime(root: Path | None = None, *, remove_files: bool = True) -> bool:
    """Stop the checkers and remove their runtime and state; the deployed checker files only with remove_files."""
    root = root or Path.home() / ".config/ai-notify"
    runtime = root / RUNTIME
    checker = root / CHECKER
    venv_python = runtime / "bin/python3"
    python = venv_python if os.access(venv_python, os.X_OK) else proc.which("python3")
    # The stop marker makes running workers exit before their files are removed.
    if python and checker.is_file() and not _quiet_ok([python, checker, "stop"]):
        print("⚠ 按需檢查器仍在退出中；保留檔案，請稍後重試解除安裝。", file=sys.stderr)
        return False
    if remove_files:
        checker.unlink(missing_ok=True)
        (root / REQUIREMENTS).unlink(missing_ok=True)
    _remove_tree(runtime)
    (root / DISABLED).unlink(missing_ok=True)
    return True

"""Use curl for Telegram Bot API requests without credentials in argv."""

from __future__ import annotations

import json
import re
from subprocess import DEVNULL, PIPE

from . import NotifyError, proc


def _call(token: str, method: str, chat_id: str = "", *args: str) -> bytes:
    if not re.fullmatch(r"[A-Za-z0-9:_-]+", token):
        return b""
    if chat_id and not re.fullmatch(r"[A-Za-z0-9_@-]+", chat_id):
        return b""
    # curl reads both credentials from stdin so they do not appear in the process list.
    config = f'url = "https://api.telegram.org/bot{token}/{method}"\n'
    if chat_id:
        config += f'data = "chat_id={chat_id}"\n'
    try:
        result = proc.run(["curl", "--config", "-", "--silent", "--max-time", "10", *args],
                          input=config.encode("ascii"), stdout=PIPE, stderr=DEVNULL)
    except NotifyError:
        return b""
    return result.stdout


def validate_token(token: str) -> bool:
    return b'"ok":true' in _call(token, "getMe")


def get_chat_id(token: str) -> str:
    try:
        chat_id = json.loads(_call(token, "getUpdates"))["result"][-1]["message"]["chat"]["id"]
    except (ValueError, TypeError, KeyError, IndexError):
        return ""
    if chat_id is None or chat_id is False:
        return ""
    return chat_id if isinstance(chat_id, str) else json.dumps(chat_id, ensure_ascii=False)


def send_test_message(token: str, chat_id: str, level: str) -> bool:
    message = (
        "✅ *Telegram Notify Installed!*\n\n"
        "AI CLI hook is active. You will receive notifications when tasks complete or require action.\n\n"
        f"🔧 Notification level: {level}"
    )
    response = _call(token, "sendMessage", chat_id, "-X", "POST", "-d", "parse_mode=Markdown",
                     "--data-urlencode", "text=" + message)
    return b'"ok":true' in response

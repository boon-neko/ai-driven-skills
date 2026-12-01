#!/usr/bin/env python3
"""
PostToolUse hook: Log Codex/Gemini CLI input/output to JSONL file.

Triggers after Bash tool calls containing 'codex' or 'gemini' commands.
Logs are stored in .claude/logs/cli-tools.jsonl

All agents (Claude Code, subagents, Codex, Gemini) can read this log.
"""

import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path


def extract_codex_prompt(command: str) -> str | None:
    """codex execコマンドからプロンプトを抽出する."""
    # パターン: codex exec [オプション...] "prompt" または 'prompt'
    # 旧形式（--full-auto 付き / 2>/dev/null 付き）にも引き続きマッチさせる
    # 新形式は後ろに 2>"$CODEX_ERR" 等が続くことがあるが、引用符で囲まれた最初の
    # プロンプトだけを取り出すため末尾の記述には依存しない
    patterns = [
        r'codex\s+exec\s+.*?--full-auto\s+"([^"]+)"',
        r"codex\s+exec\s+.*?--full-auto\s+'([^']+)'",
        r'codex\s+exec\s+(?:.*?\s)?"([^"]+)"',
        r"codex\s+exec\s+(?:.*?\s)?'([^']+)'",
    ]
    for pattern in patterns:
        match = re.search(pattern, command, re.DOTALL)
        if match:
            return match.group(1).strip()
    return None


def extract_gemini_prompt(command: str) -> str | None:
    """geminiコマンドからプロンプトを抽出する."""
    # パターン: gemini -p "prompt" または gemini -p 'prompt'
    patterns = [
        r'gemini\s+-p\s+"([^"]+)"',
        r"gemini\s+-p\s+'([^']+)'",
    ]
    for pattern in patterns:
        match = re.search(pattern, command, re.DOTALL)
        if match:
            return match.group(1).strip()
    return None


def extract_model(command: str) -> str | None:
    """コマンドからモデル名を抽出する."""
    # -m と --model の両方を拾う
    match = re.search(r"(?:^|\s)(?:-m|--model)[\s=](\S+)", command)
    return match.group(1) if match else None


def truncate_text(text: str, max_length: int = 2000) -> str:
    """テキストが長すぎる場合は切り詰める."""
    if len(text) <= max_length:
        return text
    return text[:max_length] + f"... [truncated, {len(text)} total chars]"


def log_entry(entry: dict) -> None:
    """エントリをJSONLログファイルに追記する."""
    # プロジェクト固有のログディレクトリを使用（不明な場合は記録しない）
    project_dir = os.environ.get("CLAUDE_PROJECT_DIR", "")
    if not project_dir:
        return

    log_dir = Path(project_dir) / ".claude" / "logs"
    log_file = log_dir / "cli-tools.jsonl"

    log_dir.mkdir(parents=True, exist_ok=True)
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def main() -> None:
    # フック入力をstdinから読み込む
    try:
        hook_input = json.load(sys.stdin)
    except json.JSONDecodeError:
        return

    # Bashツールコールのみ処理
    tool_name = hook_input.get("tool_name", "")
    if tool_name != "Bash":
        return

    # コマンドと出力を取得
    tool_input = hook_input.get("tool_input", {})
    tool_response = hook_input.get("tool_response", {})

    command = tool_input.get("command", "")
    output = tool_response.get("stdout", "") or tool_response.get("content", "")

    # codexまたはgeminiコマンドかどうかをチェック
    is_codex = "codex" in command.lower()
    is_gemini = "gemini" in command.lower() and "codex" not in command.lower()

    if not (is_codex or is_gemini):
        return

    # ツールタイプに基づいてプロンプトを抽出
    if is_codex:
        tool = "codex"
        prompt = extract_codex_prompt(command)
        model = extract_model(command) or "codex-default"
    else:
        tool = "gemini"
        prompt = extract_gemini_prompt(command)
        model = "gemini-3-pro-preview"

    if not prompt:
        # プロンプトを抽出できなかった場合はログをスキップ
        return

    # 成功を判定
    exit_code = tool_response.get("exit_code", 0)
    success = exit_code == 0 and bool(output)

    # ログエントリを作成
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "tool": tool,
        "model": model,
        "prompt": truncate_text(prompt),
        "response": truncate_text(output) if output else "",
        "success": success,
        "exit_code": exit_code,
    }

    log_entry(entry)

    # 通知を出力（フック出力でユーザーに表示）
    print(
        json.dumps(
            {
                "result": "continue",
                "message": f"[LOG] {tool.capitalize()} call logged to .claude/logs/cli-tools.jsonl",
            }
        )
    )


if __name__ == "__main__":
    main()

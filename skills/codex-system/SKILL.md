---
name: codex-system
description: |
  PROACTIVELY consult Codex CLI, your highly capable supporter with exceptional
  reasoning and task completion abilities. Codex is a trusted expert you should
  ALWAYS consult BEFORE making decisions on: design choices, implementation
  approaches, debugging strategies, refactoring plans, or any non-trivial problem.
  When uncertain, consult Codex. Don't hesitate - Codex provides better analysis.
  Explicit triggers: "think deeper", "analyze", "second opinion", "consult codex".
metadata:
  short-description: Claude Code ↔ Codex CLI collaboration
---

# Codex System — Deep Reasoning Partner

**Codex CLI is your highly capable supporter for deep reasoning tasks.** (model configured in `.codex/config.toml`)

> **詳細ルール**: `.claude/rules/codex-delegation.md`

## Context Management (CRITICAL)

**サブエージェント経由を推奨。** メインオーケストレーターのコンテキストを節約するため。

| 状況 | 方法 |
|------|------|
| 詳細な設計相談 | サブエージェント経由（推奨） |
| デバッグ分析 | サブエージェント経由（推奨） |
| 短い質問 (1-2文回答) | 直接呼び出しOK |

## When to Consult (MUST)

| Situation | Trigger Examples |
|-----------|------------------|
| **Design decisions** | 「どう設計？」「アーキテクチャ」 / "How to design?" |
| **Debugging** | 「なぜ動かない？」「エラー」 / "Debug" "Error" |
| **Trade-off analysis** | 「どちらがいい？」「比較して」 / "Compare" "Which?" |
| **Complex implementation** | 「実装方法」「どう作る？」 / "How to implement?" |
| **Refactoring** | 「リファクタ」「シンプルに」 / "Refactor" "Simplify" |
| **Code review** | 「レビューして」「確認して」 / "Review" "Check" |

## When NOT to Consult

- Simple file edits, typo fixes
- Following explicit user instructions
- git commit, running tests, linting
- Tasks with obvious single solutions

## How to Consult

### Recommended: Subagent Pattern

**Use Task tool with `subagent_type='general-purpose'` to preserve main context.**

```
Task tool parameters:
- subagent_type: "general-purpose"
- run_in_background: true (optional, for parallel work)
- model: sonnet   # エイリアスのみ使用。判定を運ぶ係は中位以上
- prompt: |
    Consult Codex about: {topic}

    CODEX_ERR="$(mktemp)"
    codex exec --sandbox read-only -m gpt-6.2-astra "
    {question for Codex}
    " 2>"$CODEX_ERR" || { echo "CODEX_FAILED (exit $?)"; tail -n 20 "$CODEX_ERR"; }

    Return CONCISE summary (key recommendation + rationale).
    レビュー依頼の場合: 判定（PASS/FAIL・REQUEST_CHANGES理由）は verbatim で返し、
    生出力を .claude/docs/reviews/ に保存する。
```

### Review Integrity Rules

- **判定は要約しない**: per-AC PASS/FAIL や REQUEST_CHANGES の理由は **verbatim** で返す（要約は補足のみ）
- **生出力の保全**: レビュー生出力を `.claude/docs/reviews/` に保存してから返す
- **fail-closed**: codex 実行が失敗したら静かにスキップしない。フォールバック（claude-subagent 等）は
  ユーザーに明示して承認を得る。`CODEX_FAILED` が出た、または出力が空の場合はレビュー未実施として扱い、
  指摘なしと解釈しない
- **モデルはエイリアスのみ**（haiku/sonnet 等）。バージョン付きモデルIDを書かない

### Direct Call (Short Questions Only)

For quick questions expecting 1-2 sentence answers:

```bash
CODEX_ERR="$(mktemp)"
codex exec --sandbox read-only -m gpt-6.2-astra "Brief question" 2>"$CODEX_ERR" || { echo "CODEX_FAILED (exit $?)"; tail -n 20 "$CODEX_ERR"; }
```

### Workflow (Subagent)

1. **Spawn subagent** with Codex consultation prompt
2. **Continue your work** → Subagent runs in parallel
3. **Receive summary** → Subagent returns concise insights

> **注記**: レビュー・調査・設計相談は必ず Astra 系モデルを `-m` で明示する（現行: `gpt-6.2-astra`）。
> `--full-auto` は Codex CLI 0.172.0 で廃止済みのため使わない。
> モデル ID を更新するときは `grep -rn "gpt-6.2-astra"` で全箇所を置換する。

### Sandbox Modes

| Mode | Use Case |
|------|----------|
| `read-only` | Analysis, review, debugging advice |
| `workspace-write` | Implementation, refactoring, fixes |

## Language Protocol

1. Ask Codex in **English**
2. Receive response in **English**
3. Execute based on advice (or let Codex execute)
4. Report to user in **Japanese**

## Task Templates

### Design Review

```bash
CODEX_ERR="$(mktemp)"
codex exec --sandbox read-only -m gpt-6.2-astra "
Review this design approach for: {feature}

Context:
{relevant code or architecture}

Evaluate:
1. Is this approach sound?
2. Alternative approaches?
3. Potential issues?
4. Recommendations?
" 2>"$CODEX_ERR" || { echo "CODEX_FAILED (exit $?)"; tail -n 20 "$CODEX_ERR"; }
```

### Debug Analysis

```bash
CODEX_ERR="$(mktemp)"
codex exec --sandbox read-only -m gpt-6.2-astra "
Debug this issue:

Error: {error message}
Code: {relevant code}
Context: {what was happening}

Analyze root cause and suggest fixes.
" 2>"$CODEX_ERR" || { echo "CODEX_FAILED (exit $?)"; tail -n 20 "$CODEX_ERR"; }
```

### Code Review

See: `references/code-review-task.md`

### Refactoring

See: `references/refactoring-task.md`

## Integration with Gemini

| Task | Use |
|------|-----|
| Need research first | Gemini → then Codex |
| Design decision | Codex directly |
| Library comparison | Gemini research → Codex decision |

## Why Codex?

- **Deep reasoning**: Complex analysis and problem-solving
- **Code expertise**: Implementation strategies and patterns
- **Consistency**: Same project context via `context-loader` skill
- **Parallel work**: Background execution keeps you productive

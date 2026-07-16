---
name: startproject
description: |
  Start a new project/feature implementation with multi-agent collaboration.
  Runs the design stage (via the design wrapper skill), then task creation,
  persistence, and post-implementation spec compliance review.
metadata:
  short-description: Project kickoff with multi-agent collaboration
---

# Start Project

**マルチエージェント協調でプロジェクトを開始する。**

## Overview

このスキルは3つのエージェント（Claude, Codex, Gemini）を協調させ、プロジェクト開始から実装後レビューまでをカバーする。
共通ルール（成果物の場所・Reviewer Resolution・モデルポリシー）は `design-core` スキルに従う。

## Workflow

```
Phase 1: Design Stage（design ラッパー実行）
    要件定義 → ドメイン知識 → 情報収集 → 動作洗い出し → システム設計 → 設計レビュー
    ↓
Phase 2: Implementation Plan（Claude）← 設計成果物から計画を作る
    ↓
Phase 3: Task Creation（Claude + TodoWrite）
    ↓
Phase 4: Persist Requirements & Plan ← タスクファイル + CLAUDE.md
    ↓
[Implementation...]
    ↓
Phase 5: Spec Compliance & Quality Review（Reviewer）
```

**全工程を貫く原則: 要件は会話ではなく成果物。** 設計ステージで受け入れ条件（AC）と設計を文書化し、
計画・タスク・テスト・レビュー・完了報告の全てがACを参照する。

---

## Phase 1: Design Stage

**`design` スキル（ラッパー）を実行する。** 中身は6工程:

| Step | スキル | 成果物 |
|------|--------|--------|
| 1 | `requirements` | `01-requirements.md`（AC・非ゴール・検証方法）＋ユーザー承認 |
| 2 | `domain-knowledge` | `02-domain.md`（用語・業務ルール・制約） |
| 3 | `info-gathering` | `03-research.md`（既存コード分析・技術調査） |
| 4 | `behavior-analysis` | `04-behavior.md`（正常系 N-x / 異常系 E-x）＋検証方法表の具体化 |
| 5 | `system-design` | `05-architecture.md`（構成・データモデル・データ管理）＋ユーザー承認 |
| 6 | `design-review` | `06-design-review.md`（Reviewer 判定・トレーサビリティ表） |

設計レビューが APPROVE になるまで Phase 2 に進まない。
規模による工程の省略は、呼び出し元（sin-task / para-task）のトリアージ判定にのみ従う。

---

## Phase 2: Implementation Plan

**設計成果物（01〜06）を入力として実装計画を作る。**

- 計画の各ステップに対応するAC番号を付記する（どのACにも対応しないステップはスコープクリープの兆候）
- テスト計画は `01-requirements.md` の検証方法表（AC → 対応ケース N-x/E-x）をそのまま使う
- 実装順序は `06-design-review.md` の推奨に従う

計画は設計レビュー済みの内容から機械的に導けるはずである。
**計画作成中に新しい設計判断が必要になったら、それは設計の穴** — Phase 1 の該当工程に戻る。

---

## Phase 3: Task Creation

Use TodoWrite to create tasks:

```python
{
    "content": "Implement {specific feature} (AC-1, AC-2)",
    "activeForm": "Implementing {specific feature}",
    "status": "pending"
}
```

- 各タスクに対応するAC番号を付記する
- どのACにも紐づかないタスクは作らない（必要なら先にACを追加してユーザー確認）

---

## Phase 4: Persist Requirements & Plan (IMPORTANT)

**承認された要件定義と計画を、セッションが消えても残る場所に書き込む。**
Phase 5 のレビューと完了判定は、ここで書いたファイルを「正」として参照する。

1. **設計ドキュメント（`.claude/docs/design/{feature}/`）が正**。設計ステージで作成済み
2. **タスクファイルへの書き戻し（最優先）**:
   CLAUDE.md の Workflow Conventions にタスクファイルの場所が定義されていれば、
   タスクファイルに「要件定義（AC・非ゴール・検証方法）」「承認済み計画」と
   設計ドキュメントへのパスを書き込む
3. タスクファイルの仕組みがないプロジェクトでは `docs/plans/{YYYY-MM-DD}-{feature}.md` に計画を保存する
4. プロジェクト固有のコンテキストを CLAUDE.md に追記する:

```markdown
---

## Current Project: {feature}

### Context
- Goal: {1-2 sentences}
- Design docs: .claude/docs/design/{feature}/
- Key files: {list}

### Decisions
- {Decision 1}: {rationale}

### Notes
- {Important constraints or considerations}
```

**This ensures context persists across sessions — and gives Phase 5 a ground truth to review against.**

---

## Phase 5: Spec Compliance & Quality Review (Post-Implementation)

**実装完了後、(a) 要件適合 と (b) コード品質 の2観点でレビューする。**
diffだけ渡して「良いコードか」を聞くのは不十分。**必ず要件（AC）と設計ドキュメントを一緒に渡す。**

### Reviewer Review (via Subagent)

（実行手段は design-core の「Reviewer Resolution」参照。以下は codex の例）

```
Task tool parameters:
- subagent_type: "general-purpose"
- model: sonnet   # レビュー判定を運ぶ係は中位以上（判定は verbatim で返す）
- prompt: |
    Review implementation for: {feature}

    1. Read requirements: .claude/docs/design/{feature}/01-requirements.md
       and behavior cases: 04-behavior.md
    2. Run: git diff {main branch}...HEAD
    3. Call Codex CLI:
       codex exec --sandbox read-only --full-auto "
       Review this implementation against its requirements.

       ## Requirements (Acceptance Criteria)
       {requirements}

       ## Behavior cases (normal N-x / error E-x)
       {behavior list}

       ## Diff
       {diff output}

       Part 1 — Spec compliance (most important):
       For EACH acceptance criterion:
       - Implemented? Point to the specific change.
       - Tested? Point to the specific test covering its cases (N-x/E-x)
         (or note it requires manual verification).
       - Verdict: PASS / FAIL / UNVERIFIABLE
       Then: list any changes NOT tied to any AC (scope creep),
       and confirm the non-goals were respected.

       Part 2 — Code quality:
       - Bugs, missing edge cases, security concerns
       - Consistency with existing patterns and the architecture doc

       Return: APPROVE or REQUEST_CHANGES, including the per-AC table.
       " 2>/dev/null

    4. Save the raw output to: .claude/docs/reviews/{YYYY-MM-DD}-{feature}.md

    5. Return verdict + per-AC table（**verbatim** — 要約・意訳しない）+ key findings
```

- **APPROVE** → 検証方法の表に従い、手動確認分の動作確認を実施 → 完了報告
- **REQUEST_CHANGES** → 修正して再レビュー

### Option: Multi-Session Review

大きな変更では、新しい Claude Code セッションに `git diff main...HEAD` と設計ドキュメントを
レビューさせると、実装セッションのバイアスがない視点が得られる。

### 完了報告フォーマット

完了報告は**ACごとの検証結果表**で行う。「実装しました」ではなく「各ACをこう検証した」を示す。

```markdown
## 完了報告: {feature}

| AC | 内容 | 検証 | 結果 |
|----|------|------|------|
| AC-1 | {要約} | test_xxx（N-1, E-1） | ✅ |
| AC-2 | {要約} | 手動: {コマンド} | ✅ {観測結果} |

- 非ゴール逸脱・スコープ外変更: なし
- lint / test: pass
```

---

## User Confirmation

設計ステージ完了後、実装に入る前に最終確認（in Japanese）:

```markdown
## プロジェクト計画: {feature}

### 受け入れ条件（この実装の完了基準）
{AC-1 〜 AC-N の一覧}

### 非ゴール（やらないこと）
{一覧}

### 設計サマリ（設計レビュー APPROVE 済み）
{構成・データモデルの要点。詳細: .claude/docs/design/{feature}/}

### タスクリスト ({N}個・各タスクに対応AC付き)
{Task list}

### 検証方法
{AC → 対応ケース → unit test / E2E / 手動確認 の表}

### リスクと注意点
{設計レビューの指摘から}

---
このACと計画で進めてよろしいですか？
```

承認は plan mode の承認（ExitPlanMode）または明示的な「OK」「進めて」で得る。
**曖昧な相槌を承認と見なさない。**

---

## Output Files

| File | Purpose |
|------|---------|
| `.claude/docs/design/{feature}/01〜06` | 設計ドキュメント一式。**Phase 5 レビューの基準** |
| タスクファイル or `docs/plans/{date}-{feature}.md` | 承認済み計画（設計ドキュメントへのパス付き） |
| `CLAUDE.md` | Updated with project context |
| Task list (internal) | Progress tracking |

---

## Tips

- **All Codex/Gemini work through subagents** to preserve main context
- **ACに紐づかない作業はしない**: 計画ステップ・タスク・diff の全てがいずれかのACに対応する。対応しないものが出たら要件定義に戻る
- **Update CLAUDE.md** to persist context across sessions
- **Use multi-session review** for better quality assurance
- **Ctrl+T**: Toggle task list visibility

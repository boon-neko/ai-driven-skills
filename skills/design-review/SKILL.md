---
name: design-review
description: |
  設計ステージの成果物（要件定義〜システム設計）を Reviewer が横断レビューする:
  ACの曖昧さ、ドキュメント間の整合、動作ケースの網羅、設計の穴、トレーサビリティ。
  設計ステージの最終工程として、または既存設計の妥当性確認に単体で使用。
  Use when reviewing design documents for consistency, coverage, and ambiguity before implementation.
metadata:
  short-description: 設計レビュー（06-design-review.md）
---

# Design Review

**設計ドキュメント一式を第三者視点でレビューする。** まず `design-core` スキルを読み、
Reviewer Resolution とレビューの不変条件（自己採点禁止・fail-closed・verbatim・生出力保全）に従うこと。

## 入力

- `.claude/docs/design/{feature}/01-requirements.md` 〜 `05-architecture.md`（存在するもの全て）
- 単体起動で一部しか無い場合は、あるものだけをレビュー対象とし、無いものを成果物に明記する

## Process

### 0. 鮮度チェック（レビュー前）

各ドキュメントのリビジョンヘッダを確認する:

- 下流ドキュメントの `inputs` に書かれた rev と、上流ファイルの実際の rev が一致しているか
- 不一致（上流が後から変更された）なら、**レビュー前に該当ドキュメントの更新を先に行う**（担当は design-core の「修正責務の所在」に従う）

### 1. Reviewer によるレビュー実行

（実行手段は design-core の「Reviewer Resolution」参照。以下は codex の例）

```
Task tool parameters:
- subagent_type: "general-purpose"
- run_in_background: true
- model: sonnet   # レビュー判定を運ぶ係（判定は verbatim で返す）
- prompt: |
    Design review for: {feature}

    1. Read all files under .claude/docs/design/{feature}/
    2. Call Codex CLI:
       CODEX_ERR="$(mktemp)"
       codex exec --sandbox read-only -m gpt-6.2-astra "
       Review this design document set for a feature before implementation.

       ## Documents
       {01〜05 の内容}

       Part 1 — Requirements quality:
       1. Ambiguous or untestable acceptance criteria
          (could two engineers interpret them differently?)
       2. Contradictions, missing edge cases, implicit assumptions
       3. Unresolved items ('未確認事項' / '前提・未解決事項') that block implementation

       Part 2 — Cross-document consistency:
       4. Terminology: do all documents use the glossary (02) consistently?
       5. Behavior coverage: does every AC have at least one normal case (N-x)?
          Are error cases (E-x) realistic and complete?
       6. Design coverage: does the architecture (05) answer EVERY behavior case,
          especially error cases and concurrency? List unanswered cases.
       7. Invariant ownership: does every business rule / invariant (BR-x in 02)
          have an assigned enforcement point in 05? Can any writer path
          (batch, admin tools, migrations) bypass it?
       8. Do non-goals conflict with anything in 02-05?

       Part 3 — Design quality:
       9. Data model: mixed axes, normalization issues, scaling concerns
       10. Fit with existing codebase patterns (per 03-research.md)
       11. Risks and implementation order recommendations

       Return: APPROVE or REQUEST_CHANGES, with a numbered list of findings.
       For each finding, name the document that owns the fix (01/02/03/04/05).
       " 2>"$CODEX_ERR" || { echo "CODEX_FAILED (exit $?)"; tail -n 20 "$CODEX_ERR"; }

    3. Save the raw output to: .claude/docs/reviews/{YYYY-MM-DD}-{feature}-design.md

    4. Return: verdict + findings（**verbatim** — 要約・意訳しない）
```

### 2. トレーサビリティ表の作成

レビュー結果と合わせて、AC を軸にした対応表を作る。**空欄がある行は設計の穴**:

```markdown
| AC | 動作ケース | 設計セクション（05） | 検証手段 |
|----|-----------|---------------------|---------|
| AC-1 | N-1, E-1, E-2 | データモデル, エラー処理 | unit test |
```

### 3. 成果物の作成

`.claude/docs/design/{feature}/06-design-review.md` に保存:

```markdown
# 設計レビュー: {feature}

> feature: {feature} / rev: {N} / updated-by: design-review / inputs: 01@revX〜05@revX

## 判定: APPROVE / REQUEST_CHANGES

## 指摘事項（Reviewer 原文）
| # | 指摘 | 修正先ドキュメント | 対応状況 |
|---|------|-------------------|---------|

## トレーサビリティ
{上記の表}

## レビュー対象外
- {単体起動で存在しなかったドキュメント等}
```

### 4. 指摘への対応

- **REQUEST_CHANGES** → design-core の「修正責務の所在」に従い、該当スキルの手順で
  上流ドキュメントを修正 → rev を上げ、依存ドキュメントの整合を確認 → **再レビュー**
- **APPROVE** → 06 に記録して設計ステージ完了。以降 01〜05 を変更したらレビューは無効（再レビュー）

## このスキルがやらないこと

- 指摘の修正そのもの（→ 各担当スキル。レビューと修正を同一工程で行うと自己採点になる）
- 実装後の要件適合レビュー（→ フロースキル側の実装後レビュー工程）

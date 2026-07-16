---
name: info-gathering
description: |
  設計に必要な情報を収集する: 既存コードの構造・関連実装（Gemini によるリポジトリ分析）、
  ライブラリ・技術の調査、外部システムの仕様確認。設計ステージの一工程として、
  または実装前の下調べとして単体で使用。
  Use when gathering information needed for design: existing code analysis, library research, external specs.
metadata:
  short-description: 設計に必要な情報収集（03-research.md）
---

# Info Gathering

**設計判断に必要な情報を集めて成果物化する。** まず `design-core` スキルを読み、共通ルールに従うこと。

## 目的

「調べれば分かることを推測で設計しない」ための工程。
既存コードとの整合・ライブラリの実際の仕様・外部システムの制約を、設計の材料として先に揃える。

## 入力

- `01-requirements.md`（必須）
- `02-domain.md`（あれば。用語はこの表記に従う）

## Process

### 1. 調査項目の洗い出し

ACを読み、「設計判断に必要だが今わかっていないこと」をリスト化する:

- **既存コード**: 類似機能・流用できるパターン・触ることになるモジュール
- **ライブラリ**: 候補・バージョン・APIの使い方（Context7 MCP があれば最新ドキュメントを取得）
- **外部システム**: API仕様・認証方式・レート制限
- **技術的前提**: 実行環境・パフォーマンス特性・既知の落とし穴

### 2. リポジトリ分析（Gemini via Subagent）

**小規模なら直接分析でよい**: 関連コードが数ファイル・数百行以内に収まる場合は、
サブエージェントを起動せず自分で読んで分析してよい（委譲はメインコンテキスト保護のための手段であり目的ではない）。

それ以上の規模では、Task tool でサブエージェントを起動し、Gemini でリポジトリ分析:

```
Task tool parameters:
- subagent_type: "general-purpose"
- run_in_background: true
- model: haiku   # 輸送係（CLI実行→全文保存→要約）
- prompt: |
    Research for: {feature}

    1. Call Gemini CLI:
       gemini -p "Analyze this repository for: {feature}

       Acceptance criteria:
       {AC list}

       Provide:
       1. Repository structure and architecture relevant to this feature
       2. Existing code and patterns to reuse
       3. Modules that will need changes
       4. Technical considerations and risks
       " --include-directories . 2>/dev/null

    2. Save full output to: .claude/docs/design/{feature}/gemini-raw.md

    3. Return CONCISE summary (5-7 bullet points)
```

Gemini CLI が使えない環境では、Explore サブエージェントによるコードベース調査で代替する。

### 3. ライブラリ・外部仕様の調査

- ライブラリの使い方は **Context7 MCP** で最新ドキュメントを取得する（記憶で書かない）
- 必要に応じて WebSearch / `research-lib` スキルを併用
- 深い調査になる場合は `/orchestra:research` に切り出す

### 4. 成果物の作成

`.claude/docs/design/{feature}/03-research.md` に保存:

```markdown
# 情報収集: {feature}

> feature: {feature} / rev: {N} / updated-by: info-gathering / inputs: 01@rev{X}, 02@rev{X}

## 既存コード分析（Gemini）
- 関連モジュール: {パスと役割}
- 流用できるパターン: {...}
- 変更が必要な箇所: {...}

## ライブラリ・技術調査
| 項目 | 結論 | 根拠（ドキュメント・バージョン） |
|------|------|--------------------------------|

## 外部システム・API
- {仕様・制約・認証方式}

## 設計への示唆
- {調査結果から導かれる設計上の推奨・回避事項。関連AC付き}

## 未解決の調査項目
- {調べきれなかったこと。設計レビューで扱う}
```

ルール:

- **結論には根拠を付ける**（どのドキュメント・どのコードを見たか）。根拠のない結論は「推測」と明記する
- 調査で新しい制約が見つかり要件に影響する場合は、`01-requirements.md` の更新をユーザーに提案する

## このスキルがやらないこと

- 要件の追加・変更の確定（→ `requirements` 経由でユーザー承認）
- アーキテクチャの決定（→ `system-design`。ここでは材料集めまで）

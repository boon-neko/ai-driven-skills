---
name: design-core
description: |
  設計ステージの共通基盤。設計ドキュメントの保存場所・命名・相互参照ルール、Reviewer Resolution、
  サブエージェント委譲のモデルポリシーを定義する。設計系スキル（requirements / domain-knowledge /
  info-gathering / behavior-analysis / system-design / design-review / design）は必ず最初にこれを読む。
  Use when running any design-stage skill, or when you need the shared conventions for design artifacts.
metadata:
  short-description: 設計ステージ共通基盤（保存場所・相互参照・Reviewer）
---

# Design Core

**設計ステージの全スキルが従う共通ルール。** 各設計スキルは作業開始前にこのスキルを読み込み、
ここで定義された場所・フォーマット・参照ルールに従う。

## 原則

1. **設計は会話ではなく成果物。** 全ての設計判断はファイルに落とす。セッションが消えても設計は残る
2. **各ドキュメントは相互参照で繋がる。** AC番号（AC-N）を共通キーとして、
   動作・システム構成・レビューが全て要件にトレースできる状態を保つ
3. **後工程は前工程の成果物だけを信頼する。** 会話中の口頭合意はカウントしない。
   成果物に書かれていないことは決まっていない

## 設計ドキュメントの保存場所

```
.claude/docs/design/{feature}/
├── 01-requirements.md   # 要件定義（AC・非ゴール・検証方法）        ← requirements
├── 02-domain.md         # ドメイン知識（用語・業務ルール・制約）      ← domain-knowledge
├── 03-research.md       # 情報収集（既存コード・ライブラリ・技術調査） ← info-gathering
├── 04-behavior.md       # 正常系・異常系の動作一覧                  ← behavior-analysis
├── 05-architecture.md   # システム構成・データ管理方法               ← system-design
└── 06-design-review.md  # 設計レビュー結果                         ← design-review
```

- `{feature}` はケバブケースの機能名（例: `user-notification`）。タスク番号があれば `052-user-notification` のように前置する
- CLAUDE.md の Workflow Conventions に `Design Docs Location` が定義されていればそちらを優先する
- 既存ファイルがある場合は上書きせず、変更点を明示して更新する（AC番号の振り直し禁止。追加は AC-N+1、削除は取り消し線）

## リビジョンヘッダ（全ドキュメント必須）

各設計ドキュメントの冒頭に以下を置き、更新のたびに rev を上げる:

```markdown
> feature: {feature} / rev: {N} / updated-by: {スキル名} / inputs: {参照した成果物とそのrev（例: 01@rev2, 02@rev1}）
```

- **依存先の rev が上がったら、依存元のドキュメントは「古い可能性がある」**。
  設計レビュー（`design-review`）は inputs の rev と実ファイルの rev の不一致を検出したら指摘する
- レビュー済み（06 が APPROVE）の後に 01〜05 のいずれかが変更されたら、**レビューは無効**。再レビューが必要
- ユーザー承認済みの成果物（01, 05）を変更したら、rev を上げて**再承認**を得る

## 成果物の契約（オーナーシップと単一書き手の原則）

各成果物には**オーナースキルが1つ**だけあり、**そのスキルの手順を経ずに編集しない**:

| 成果物 | オーナースキル | 内容 |
|--------|---------------|------|
| `01-requirements.md` | `requirements` | AC・非ゴール・検証手段 |
| `02-domain.md` | `domain-knowledge` | 用語集・業務ルール（BR-x）・制約 |
| `03-research.md` | `info-gathering` | 既存コード分析・技術調査 |
| `04-behavior.md` | `behavior-analysis` | 正常系（N-x）・異常系（E-x）・AC↔ケース対応 |
| `05-architecture.md` | `system-design` | 構成・データモデル・データ管理・エラー処理方式 |
| `06-design-review.md` | `design-review` | レビュー判定・トレーサビリティ表 |

- **単一書き手**: 各スキルは自分の成果物だけを書く。他の成果物に問題を見つけたら、
  直接編集せず「修正責務の所在」に従いオーナースキルの手順で修正する
- **入力は「存在する上流成果物」**: 各スキルは自分より番号の小さい成果物のうち存在するものを読む。
  スキルは「どのフローから呼ばれたか」を知らなくてよい — 成果物さえあれば単体で動く
- **各成果物は自己完結**: 読み手が会話ログなしに理解できる状態で書く

## 参照の書き方

- 要件への参照は **AC番号**（`AC-3`）で行う。ファイル内の行番号や「上で述べた」参照は禁止
- ドメイン用語は `02-domain.md` の用語集の表記を正とする。スキル間で表記ゆれを作らない
- 動作ケースは `04-behavior.md` の **ケースID**（`N-1` 正常系 / `E-1` 異常系）で参照する
- 成果物間の対応（AC → ケース → 設計 → 検証）は、各成果物が上流のIDを参照する形で表現し、
  横断ビュー（トレーサビリティ表）は `06-design-review.md` だけが持つ

## 設計ステージ完了の定義

**`06-design-review.md` の判定が APPROVE であること。** フロースキル（startproject / sin-task / para-task）は
設計ステージの内部工程に依存せず、この完了条件だけを確認して次工程に進む。
APPROVE 後に `01`〜`05` が変更されたら完了状態は無効（再レビュー）。

## 修正責務の所在（レビュー指摘の戻し先）

設計レビューや後工程で問題が見つかったとき、**どのドキュメントを直すか**は問題の種類で決まる。
下流のドキュメントで上流の内容を黙って再定義しない:

| 問題の種類 | 直す場所 | 担当スキル |
|-----------|---------|-----------|
| ACの曖昧さ・矛盾・不足 | `01-requirements.md` | `requirements` |
| 用語のゆれ・業務ルールの誤り | `02-domain.md` | `domain-knowledge` |
| 調査不足・根拠のない前提 | `03-research.md` | `info-gathering` |
| 動作ケースの漏れ・期待動作の未定義 | `04-behavior.md` | `behavior-analysis` |
| 構成・データモデルの構造的問題 | `05-architecture.md` | `system-design` |

上流を直したら、その rev を参照している下流ドキュメントの整合を確認して inputs を更新する。

## 前提ドキュメントが無い場合

依存する前工程の成果物が存在しない場合（例: `behavior-analysis` 単体起動時に `02-domain.md` が無い）:

1. **要件定義（`01-requirements.md`）だけは必須。** 無ければ先に `requirements` スキルを実行する
2. それ以外の前提ドキュメントは「無し」として進めてよいが、成果物の冒頭に
   `> 前提: 02-domain.md 未作成の状態で作成` と明記する

## Reviewer Resolution（設計レビュー・実装レビュー共通）

レビューの実行手段は、CLAUDE.md の Workflow Conventions の `Reviewer` で決まる:

| Reviewer | 実行方法 |
|----------|----------|
| `codex`（デフォルト） | サブエージェント経由で `codex exec --sandbox read-only --full-auto "..."` を実行 |
| `claude-subagent` | サブエージェント（general-purpose）に**レビュープロンプトを直接実行**させる。Codex CLI が使えない現場向け。実装・設計の経緯を知らない新しいコンテキストである点が重要 |
| `human` | レビュー資料（設計ドキュメント・チェック観点）を整形してユーザーに提示し、判定を待つ |

未定義の場合は `codex`、Codex CLI 未導入なら `claude-subagent` にフォールバック。

### レビューの不変条件（全 Reviewer 共通）

- **自己採点禁止**: 判定するのは Reviewer であり、設計・実装したメインセッション自身ではない
- **fail-closed**: Reviewer の実行に失敗した場合（CLI未導入・認証切れ・タイムアウト等）、レビューを静かにスキップしない。
  別 Reviewer へのフォールバックは**ユーザーに明示して承認を得てから**。レビューなしで次工程に進まない
- **判定は要約しない**: サブエージェントは Reviewer の判定部分（指摘事項・APPROVE/REQUEST_CHANGES）を
  **verbatim（原文のまま）**で返す。要約してよいのは補足説明のみ。小型モデルの失敗は「省略」の形で起きる
- **生出力の保全**: レビューの生出力を `.claude/docs/reviews/` に保存してから要約を返す

## サブエージェント委譲のモデルポリシー

- **エイリアスのみ使用**（バージョン付きモデルIDをスキルに書かない）。現場で変える場合は CLAUDE.md の `Wrapper Model`
- 輸送係（CLI実行→全文保存→要約）= `haiku`
- レビュー判定を運ぶ係 = `sonnet` 以上（判定は verbatim で返す）
- 大きな出力が予想される Codex/Gemini 呼び出しは、メインコンテキストを守るため必ずサブエージェント経由で行う

## ユーザー承認のルール

- 承認が必要な箇所（AC確定・設計確定）では、明示的な「OK」「進めて」または plan mode の承認を得る。
  **曖昧な相槌を承認と見なさない**
- 承認済みの成果物を変更する場合は、変更点を明示して再承認を得る

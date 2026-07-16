---
name: design
description: |
  設計ステージを一括実行するラッパー: 要件定義 → ドメイン知識 → 情報収集 →
  正常系・異常系の動作洗い出し → システム構成・データ管理設計 → 設計レビュー。
  /orchestra:design {feature} で起動。startproject / sin-task / para-task の設計ステージとしても呼ばれる。
  Use when starting the design stage for a feature, or when the user asks to "design" something end to end.
metadata:
  short-description: 設計ステージ一括実行（要件定義〜設計レビュー）
---

# /design {feature}

**設計ステージの6工程を順に実行し、レビュー済みの設計ドキュメント一式を作る。**

まず `design-core` スキルを読み込むこと。各 Step の作業内容の正は各スキル本体にある —
このラッパーは**順序・承認ゲート・規模による省略・差し戻しの制御**のみを担う。
各工程スキルは呼び出し元を知らない独立部品であり、**順序と省略の知識はこのスキルだけが持つ**。

## フロー

```
Step 1: requirements        要件定義（AC・非ゴール・検証方法）
    ↓  ◆ユーザー承認ゲート①: 「このACで完了か」
Step 2: domain-knowledge    ドメイン知識（用語・業務ルール・制約）
    ↓
Step 3: info-gathering      情報収集（既存コード・ライブラリ・外部仕様）※Step 2 と並行可
    ↓
Step 4: behavior-analysis   正常系・異常系の動作洗い出し + 検証マッピング（AC→ケース→検証手段）
    ↓
Step 5: system-design       システム構成・データ管理方法
    ↓  ◆ユーザー承認ゲート②: データモデル・主要設計判断
Step 6: design-review       設計レビュー（Reviewer による横断チェック）
    ↓
REQUEST_CHANGES → 修正責務の所在に従い該当 Step へ差し戻し → 再レビュー
APPROVE → 設計ステージ完了
```

## 実行ルール

### 起動時

1. `$ARGUMENTS` から `{feature}` を決める（タスク番号があれば `052-{feature}` 形式）
2. `.claude/docs/design/{feature}/` に既存ドキュメントがあれば、リビジョンヘッダを確認し
   **途中から再開する**（完成済みの工程はスキップし、rev 不整合があれば該当工程からやり直す）
3. 進行状況をタスク化する（Step 1〜6 を1タスクずつ。TodoWrite があればそれを使う）

### 各 Step 共通

- 各 Step は対応するスキル（`requirements` / `domain-knowledge` / `info-gathering` /
  `behavior-analysis` / `system-design` / `design-review`）を読み込み、その手順に従う
- **成果物を書いてから次の Step へ進む**。会話だけで先に進まない
- Step 2（ユーザーへの質問中心）と Step 3（調査サブエージェント中心）は並行実行してよい:
  Step 3 の Gemini リサーチをバックグラウンドで起動してから Step 2 の質問を始める
- 各 Step で上流ドキュメントの問題（ACの曖昧さ等）が見つかったら、design-core の
  「修正責務の所在」に従いその場で上流を修正し、rev を上げてから続行する。
  **AC の変更だけは必ずユーザー再確認を挟む**（変更した AC のみの局所再承認でよい — design-core 参照）

### 承認ゲート

- **ゲート①（Step 1 直後）**: AC・非ゴール・検証方法を提示し、「このACが全て満たされたら完了、
  という認識で合っていますか？」の明示承認を得る。承認なしで Step 2 以降に進まない
- **ゲート②（Step 5 内）**: データモデルの代替案比較と主要設計判断（D-x）の承認を得る
- 承認後に対象ドキュメントを変更した場合は再承認（design-core のルール）

### 差し戻しループ（Step 6 後）

- REQUEST_CHANGES の指摘ごとに修正先ドキュメントが指定されている。該当スキルの手順で修正し、
  依存ドキュメントの inputs を更新してから**再レビュー**する
- 差し戻しが3周を超えたら、機械的に回し続けず**ユーザーに状況を報告して方針を仰ぐ**
  （要件が大きすぎる・分割すべき等のシグナル）

### 規模による省略（このスキルが唯一の規定箇所）

呼び出し元（sin-task / para-task / startproject）は**規模判定 S/M/L の値だけを渡す**。
どの工程を省略・簡略化するかはこのスキルが決める:

| 規模 | 省略・簡略化 |
|------|-------------|
| **S** | Step 2 / Step 3 省略可（既知ドメイン・調査不要の軽微修正）。Step 4 は簡略化可（正常系1 + 主要な異常系のみ）。Step 5 はデータモデル変更が無ければ省略可。Step 6 は軽量版（ACの曖昧さと検証可能性のみ）でよい |
| **M** | フル実行（Step 3 の Research は軽量でも可） |
| **L** | フル実行必須 |

**規模に関わらず省略不可**: Step 1（AC文書化）・ゲート①・Step 6（設計レビュー。S は軽量版可）。
規模指定が無い場合は M として扱う。迷ったら大きい方に倒す。

## 完了の定義と報告

設計ステージの完了 = **`06-design-review.md` が APPROVE**（design-core の定義）。
呼び出し元フローはこの条件だけを確認すればよい。

```markdown
## 設計完了: {feature}

- 成果物: .claude/docs/design/{feature}/ （01〜06）
- 受け入れ条件: AC-1〜AC-N（承認済み）
- 動作ケース: 正常系 {n}件 / 異常系 {m}件
- 設計レビュー: APPROVE（{n}件の指摘に対応済み）
- 未解決事項: {あれば列挙}
```

この後の工程（計画・タスク化・実装）は startproject / sin-task / para-task が引き継ぐ。
単体起動の場合は「実装に進むなら `/orchestra:sin-task` または `plan` スキル」と案内する。

## IMPORTANT

- Step の順序を入れ替えない（並行可と明記した Step 2/3 を除く）
- 承認ゲートを飛ばさない。曖昧な相槌を承認と見なさない
- 設計レビューなしで「設計完了」と報告しない（fail-closed — Reviewer が使えない場合は design-core のフォールバックに従う）
- 成果物に書かれていない設計判断を実装工程に持ち込まない

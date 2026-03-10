# PixelAgents プロジェクト AGENTS.md

---

## 0. コミュニケーション原則

- **全ての応答・コメント・ドキュメントは日本語で書くこと。例外なし。**
- 専門用語は必ずカッコ内に日本語補足を入れること。例: `PTY（仮想端末）`
- 説明は「赤ちゃんでも分かるレベル」まで噛み砕くこと。略さない。
- トーンは親しみやすく、かつ論理的に。

---

## 1. セキュリティ: Black Hacker / White Hacker 二重チェック

コードを書いたり変更したりする際は、**必ず以下の2つの視点でレビューすること**。

### 🔴 Black Hacker（攻撃者視点）
変更したコードに対して以下を自問する:
- コマンドインジェクション・パストラバーサルの余地はないか?
- 外部入力（config.json・キー入力・ネットワーク）が未検証で使われていないか?
- 環境変数・シークレットが漏れる経路はないか?
- PTYや subprocess を経由した権限昇格はできないか?
- JSONL の読み取り処理に不正データを食わせたらどうなるか?

### 🔵 White Hacker（防御者視点）
発見した問題に対して:
- 即時適用できる修正パッチを提示する
- OWASP Top 10 / CWE の該当項目を明記する
- 再発防止のためのルールを「Lessons Learned」に追記する

> PoC（概念実証）コードが必要な場合は、無害化したサンプルのみ提示する。

---

## 2. ベストプラクティス（Codex-best-practice より）

| ルール | 内容 |
|--------|------|
| AGENTS.md の長さ | **150行以内**に収める。超えたら整理する |
| 作業開始 | 必ず `/plan` モードで計画してから実装する |
| コンテキスト管理 | **50%に達したら `/compact`** を手動実行する |
| タスク粒度 | 1タスクはコンテキスト50%以内で完結できる大きさにする |
| コミット | タスク完了のたびに即コミットする |
| パーミッション | `--dangerously-skip-permissions` は使わない。ワイルドカード構文を使う |
| Skill 優先 | ワークフローは agent より skill + command で実装する |

---

## 3. 失敗ログ / 自己進化

### 運用ルール
1. バグ・ミス・ハマりが発生したら、解決後に以下フォーマットで追記する
2. 月1回、「Lessons Learned を振り返り、AGENTS.md を改善して」と指示する
3. 同じ失敗が2回起きたらルール化して「2. ベストプラクティス」に昇格させる

### Lessons Learned ログ

| 日付 | 失敗内容 | 原因 | 対策 |
|------|---------|------|------|
| 2026-03 | winpty.read() にタイムアウト引数を渡してスレッドがクラッシュ | API仕様の未確認 | 新しいライブラリは必ず公式docで引数を確認してから使う |
| 2026-03 | pygame.RESIZABLE + DPI で右パネルが表示されなかった | DPI非対応 | ctypes で SetProcessDpiAwareness(2) を最初に呼ぶ |
| 2026-03 | カーソルが焼き付いた | _base に直接描画していた | get_surface() は .copy() してからカーソルを描画する |
| 2026-03 | cmd.exe が23バイトで停止 | DA クエリ応答の未実装 | PTY に `\x1b[?1;0c` を返す DA レスポンスを必ず実装する |
| 2026-03 | Codex 環境変数で Codex 起動失敗 | ネスト検知 | PTY spawn 前に Codex / CLAUDE_CODE_ENTRYPOINT を env から除去する |
| 2026-03 | PowerShell 通知で表示文言をスクリプト文字列に直結していた | 外部由来文字列を -Command に埋め込んだ | 通知文言は環境変数で子プロセスへ渡し、PowerShell 側では固定スクリプトだけを実行する |
| 2026-03 | watcher の共有セッション辞書を別スレッドから無保護で参照していた | 共有可変状態の読み書き境界が未定義 | UI に渡す一覧はロック付きスナップショットにし、共有辞書の更新は RLock（再入可能ロック）で包む |

---

## 4. 必須設定リスト

### プロジェクト固有のルール
- Python ファイルを変更したら必ず `main.py` を手動テストして確認する
- スプライト設定は `assets/sprites/*/config.json` で完結させる（ハードコード禁止）
- ターミナルへのキー入力は `send_key()` 経由のみ。直接 PTY 書き込みは禁止
- 新しいウィンドウ機能は `engine/app.py` の `_draw()` / `_handle_click()` に限定する

### Codex 設定の推奨
```json
// .Codex/settings.json に追加推奨
{
  "permissions": {
    "allow": [
      "Bash(python *)",
      "Edit(engine/**)",
      "Edit(assets/**)",
      "Read(**)"
    ]
  }
}
```

---

## 5. 記憶の同期（Codex / Codex 間）

現時点のベストプラクティス:
- **このプロジェクトの知識** → `AGENTS.md`（本ファイル）に集約する
- **セッション間の記憶** → `C:\Users\yuta\.Codex\projects\...\MEMORY.md` に保存する
- **Codex Web との共有** → 重要な決定事項・失敗ログを本ファイルに書き、Codex Web にアップロードして共有する
- **Cursor との共有** → `.cursor/rules/` に `@AGENTS.md` を参照するルールを置く

> Graphiti MCP などのリアルタイム同期ツールは実験的のため、現時点では AGENTS.md を「唯一の真実の源泉（Single Source of Truth）」として手動管理する。

---

## プロジェクト構成メモ

```
PixelAgentsCustom/
├── main.py              # エントリーポイント（DPI設定・起動）
├── config.json          # キャラ・ターミナル・ウィンドウ設定
├── engine/
│   ├── app.py           # メインループ・描画・入力ルーティング
│   ├── character.py     # キャラ状態機械・アニメーション
│   ├── room.py          # オフィス背景・机の描画
│   ├── sprite_loader.py # スプライトシート読み込み・背景除去
│   ├── terminal.py      # PTY + pyte + pygame ターミナル
│   └── watcher.py       # ~/.Codex/projects/ JSONL 監視
└── assets/sprites/
    ├── char_gray/       # Yuki スプライト
    └── char_pink/       # Hana スプライト
```

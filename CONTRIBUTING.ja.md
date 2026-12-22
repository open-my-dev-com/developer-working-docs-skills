# 貢献ガイド

<a href="CONTRIBUTING.md">English</a> · <a href="CONTRIBUTING.ko.md">한국어</a> · 日本語

このリポジトリのスキルを修正したり追加したりする方のためのドキュメントです。リポジトリ構成、スキルの検証、リリース、スキルの追加手順を説明します。

## リポジトリ構成

```text
.
├── skills/               スキルの原本。スキルごとにフォルダが1つ
├── agents/               Claude Code用のレビューエージェント (言語レビュー、実装可能性レビュー)
├── hooks/                フックの設定と編集後のチェックスクリプト
├── evals/                スキルの検証ケース
├── tools/                メンテナンス用スクリプト (文言のチェックと翻訳の適用)
├── docs/images/          READMEで使う画像と生成スクリプト
└── .claude-plugin/, .codex-plugin/, .agents/plugins/, .antigravity-plugin/
                          ツールごとのプラグインマニフェスト
```

スキルフォルダ1つの構成は次のとおりです。ドキュメントを作らないスキルには `labels/` と `assets/` がありません。

```text
skills/write-requirements-spec-html/
├── SKILL.md              手順とルール
├── scripts/              原本のJSONを検査し、HTMLとMarkdownにレンダリング
├── labels/               言語ごとの文言
├── references/           必要なときだけ読む参考資料 (ある場合)
└── assets/example/       サンプルの原本とレンダリング結果
```

リポジトリのルートがすべてのツールで `dev-docs` プラグインであり、各ツールは `skills/` をそのプラグインのスキルとして読み込みます。

## スキルの検証

`evals/` には `claude plugin eval` (Claude Code) 用のケースがあります。ユーザーが入力しそうなリクエストと、その結果を採点する基準で構成され、根拠がないときにスキルが作り話をしないか、リクエストが担当のスキルに届くかを確認します。スキルを修正したあとに実行してください。実行にはご自身のモデル使用量が使われます。

```bash
claude plugin validate .                               # プラグイン構造の検証
claude plugin eval .                                   # すべてのケース
claude plugin eval . --case api-without-basis --runs 1 --ablation none
claude plugin eval . --tag writes --scaffold --allow-tools Write Edit Bash   # ドキュメントを実際に書くケース
claude plugin eval . --tag fixture --scaffold --allow-tools Bash             # 用意したファイルから始めるケース
python3 tools/labels.py check                          # 言語ファイルの不足している文言とプレースホルダー
python3 tools/escape_test.py
python3 tools/smoke.py                           # 原本に入れた悪意のある文字列が HTML でマークアップにならないか
python3 tools/descriptions.py                          # スキルの frontmatter(YAML として読めるか、説明が英語のみで 1024 文字以内か)
```

## リリース

変更は `develop` ブランチに集め、一つのバージョンにまとめて `main` に上げます。プルリクエストは `develop` に向けて開き、その変更で起こりうる問題、確認したこと、確認できなかったことを短く書きます。`CHANGELOG.md` とアップグレード案内には `## Next` の下に書きます。`develop` にマージしてもリリースは出ません。`develop` を `main` にマージするときに `## Next` にバージョン番号を付け、マニフェストのバージョンを一度だけ上げます。そのマージがリリースです。待てない修理だけを `main` に直接上げます。

すでにインストールしているユーザーは、プラグインのバージョンが変わらないと新しい内容を受け取れません。ユーザーに届ける変更を `main` にマージするときは、バージョンも一緒に上げます。

```bash
python3 tools/version.py            # 現在のバージョン。3つのマニフェストが一致しているか確認
python3 tools/version.py 0.3.0      # 3つのマニフェストのバージョンをまとめて変更
```

| 上げる桁 | 場合 |
|---|---|
| 3桁目 (0.2.0 → 0.2.1) | バグ修正、文言の修正。作成済みのドキュメントには影響しません |
| 2桁目 (0.2.0 → 0.3.0) | スキルの追加、原本の形式への項目の追加。作成済みのドキュメントはそのままレンダリングされます |
| 1桁目 (0.x → 1.0.0) | 作成済みのドキュメントの原本を修正する必要がある変更 |

バージョンごとに `skills/upgrade-dev-docs/references/upgrade-notes.md` にも節を書きます。すでにドキュメントがあるプロジェクトで、そのバージョンのために必要な作業を書きます (なければ "Nothing to do")。`upgrade.py look` がそのプロジェクトのエージェントにこの内容を示し、節がないと `tools/version.py` が失敗します。

変更内容はバージョンごとに `CHANGELOG.md` に記録し、マージしたコミットに `v0.3.0` の形式でタグを付けます。

## スキルの追加

1. `skills/<スキル名>/SKILL.md` を作成します。フォルダ名と `name` の値は同じにし、小文字、数字、ハイフンだけを使います。
2. 複数のツールで使えるようにします。frontmatterには標準のフィールドである `name` と `description` を使い、スキル内のファイルはスキルフォルダからの相対パスで指し、特定のツールにしかない機能には依存しません。
3. すべてのREADME (`README.md`, `README.ko.md`, `README.ja.md`) のスキル表に1行を追加します。
4. プラグインの説明に反映が必要な場合は、ツールごとのマニフェストを修正します。
5. リポジトリのルートで `claude plugin validate .` を実行して検証します。
6. [リリース](#リリース)の基準に従ってバージョンを上げ、`CHANGELOG.md` に記録します。

## コントリビューションのライセンス

コントリビューションは、このリポジトリのライセンスである Apache License 2.0 で提供されます ([LICENSE](LICENSE))。

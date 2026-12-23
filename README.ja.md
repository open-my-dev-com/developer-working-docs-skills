<h1 align="center">developer-working-docs-skills</h1>

<p align="center">開発者と AI FDE(Forward Deployed Engineer)のために、ソフトウェアプロジェクトの業務ドキュメントをリポジトリ内で管理する Agent Skills 集です。要件、設計、テスト仕様書、計画、チームのルールを同じ方法で書き、ID で管理します。</p>

<p align="center">
  <img alt="Agent Skills" src="https://img.shields.io/badge/Agent%20Skills-SKILL.md-0b6b5d">
  <img alt="Claude Code plugin" src="https://img.shields.io/badge/Claude%20Code-plugin-d97757">
  <img alt="Codex plugin" src="https://img.shields.io/badge/Codex-plugin-412991">
  <img alt="Antigravity plugin" src="https://img.shields.io/badge/Antigravity-plugin-4285f4">
  <img alt="Python 3.9+, standard library only" src="https://img.shields.io/badge/Python%203.9%2B-stdlib%20only-3776ab?logo=python&logoColor=white">
  <img alt="13 languages" src="https://img.shields.io/badge/output-13%20languages-5d6b78">
</p>

<p align="center"><a href="README.md">English</a> · <a href="README.ko.md">한국어</a> · 日本語</p>

<p align="center">
  <img alt="要件、設計、テスト仕様書、進行管理へとつながるドキュメントの流れ" src="docs/images/hero.ja.png" width="820">
</p>

## 目次

- [必要なもの](#必要なもの)
- [クイックスタート](#クイックスタート)
- [スキル](#スキル)
- [動作の仕組み](#動作の仕組み)
- [出力物](#出力物)
- [インストール](#インストール)
- [言語](#言語)
- [コントリビュート](#コントリビュート)

## 必要なもの

すべてのスキルが Python スクリプトでドキュメントを扱うため、Python 3.9 以上が必要です。標準ライブラリだけを使うので、別途インストールするパッケージはありません。

1. インストールされているか確認します。

   ```bash
   python3 --version      # Windows: python --version または py -3 --version
   ```

2. `Python 3.9` 以上が表示されない場合はインストールします。

   | OS | インストール |
   |---|---|
   | Windows | [python.org/downloads](https://www.python.org/downloads/) からインストーラーをダウンロードして実行し、最初の画面で "Add python.exe to PATH" を選択します |
   | macOS | `brew install python` または [python.org/downloads](https://www.python.org/downloads/) |
   | Ubuntu, Debian | `sudo apt install python3` |

3. ターミナルを開き直し、手順 1 をもう一度実行してバージョンが表示されることを確認します。

## クイックスタート

<p align="center">
  <img alt="ユーザーの依頼、エージェントの作業、リポジトリに残るものを四つの例で示す図" src="docs/images/flow.ja.png" width="820">
</p>

### 1. プラグインのインストール

Claude Code の場合です。ほかのツールは[インストール](#インストール)を参照してください。

```text
/plugin marketplace add open-my-dev-com/developer-working-docs-skills
/plugin install dev-docs@developer-working-docs-skills
```

### 2. プロジェクトのセットアップ

プロジェクトごとに一度実行します。スキル名で直接呼び出すか、言葉で依頼します。

```text
/dev-docs:init-dev-docs
```

```text
このプロジェクトをもとに、dev-docs のスキルを使ってドキュメントを作って。
```

個人用フォルダをバージョン管理から除外し、ドキュメントの言語を記録し、プロジェクトに既にあるものを調べたうえで、どのドキュメントをどの順で作るかを提案します。その後の進め方はプロジェクトの状況によって異なります。

### 3-A. 新規プロジェクト

要件から順に作ります。最初から細かく伝える必要はありません。やりたいことを伝えると、スキルが必要なことを質問しながら進めます。

```text
/dev-docs:define-working-rules
ブランチ名とコミットメッセージのルールを決めたい。

/dev-docs:discuss-requirements
お客様からこういう内容の要件が届いた。一度内容を確認してもらえる?
注文変更の議事録があるので、この内容をもとに要件を整理したい。

注文キャンセルの業務プロセスを整理したい。
システムアーキテクチャを設計したい。
データベース設計を始めよう。
注文一覧画面を設計したい。
```

### 3-B. すでに進行中のプロジェクト

既存のコードとドキュメントを先に要件へ移します。

```text
/dev-docs:extract-requirements
すでにあるコードとドキュメントから要件を整理したい。

どの要件にも紐付いていないファイルを見せて
コードから読み取った要件のうち、確認が必要なものをまとめて
```

コードから読み取った内容は、意図した動作だとユーザーが確認するまで、未検討の状態のままになります。要件がそろったら、3-A と同じ方法で設計とテストのドキュメントを続けます。

### 4. 作業中に

```text
配送先の変更はどう決まって、理由は何だった?
REQ-ORD-002 が変わると、どこに影響する?
明日の購買チームとの会議の資料を作って
src/order/price.ts の単体テスト仕様書を書いて
IT-ORDR に有効期限切れカードのケースを追加して
注文一覧画面の設計書を読んで実装して。
```

スキルは依頼の内容に応じて選ばれます。直接呼び出すときは `/dev-docs:<スキル名>` と入力します。

### 5. プラグインを更新したあと

プラグインが新しいバージョンになっても、作成済みのドキュメントは自動では変わりません。セッション開始時に「ドキュメントが以前のバージョンのままです」という案内が出たら、次のように依頼します。

```text
dev-docs が更新された。このプロジェクトのドキュメントを新しいバージョンに合わせて。
```

直接呼び出すときは `/dev-docs:upgrade-dev-docs` です。エージェントが、その間のバージョンの変更内容と新しいバージョンの検査をもとに作業一覧を作り、このプロジェクトに該当するものを伝えます。以前の基準では求められず空いていた内容 (質問の背景、業務要件など) をユーザーと一緒に埋めたあと、すべてのドキュメントを新しいバージョンで作り直し、バージョンを記録します。先送りした項目は理由とともに記録に残ります。コミットは行いません。

> [!NOTE]
> これらのスキルはまだ改善を続けています。使用中に問題があったり、期待と違う動作をした場合は、[Issue](https://github.com/open-my-dev-com/developer-working-docs-skills/issues/new/choose) でお知らせください。

## スキル

必ず実行する必要があるのは、プロジェクト設定(`init-dev-docs`)だけです。それ以外は、必要なドキュメントができたときに、そのドキュメントのスキルだけを使います。ほかのドキュメントはすべて要件を根拠にするため、要件を先に作る順序をおすすめします。

次の表は、状況ごとにどのような依頼をするとどのスキルが使われるかをまとめたものです。依頼の文言は例であり、同じ意味であれば別の言い方でもかまいません。各スキルの詳しい手順とルールは、それぞれのフォルダにある `SKILL.md` に書かれています。

### 準備

プロジェクト設定は必須で、残りの三つは該当する場合にだけ使います。

| スキル | いつ | こう依頼します |
|---|---|---|
| [`init-dev-docs`](skills/init-dev-docs) | プロジェクトで最初に使うとき(必須、一度だけ) | 「このプロジェクトをもとに、dev-docs のスキルを使ってドキュメントを作って。」 |
| [`define-working-rules`](skills/define-working-rules) | ブランチ、コミット、レビューの方法やチームツールの使う範囲を決めておきたいとき(任意) | 「ブランチ名とコミットメッセージのルールを決めたい。」 |
| [`define-coding-rules`](skills/define-coding-rules) | 実装を始める前に、コーディング規約と検査コマンドを決めておきたいとき(任意) | 「コーディング規約を決めたい。」 |
| [`adopt-company-format`](skills/adopt-company-format) | 顧客や会社が定めた様式で提出しなければならないとき(該当する場合のみ) | 「要件定義書をこの Excel の様式で提出しないといけない。」 |

### 要件

出発点は、手元にある資料に応じて次の三つのどれかです。その後の設計とテストは、合意した要件を根拠にします。

| スキル | いつ | こう依頼します |
|---|---|---|
| [`discuss-requirements`](skills/discuss-requirements) | まだ整理された資料がなく、対話で要件を決めていくとき | 「注文変更の要件を整理したい。」 |
| [`write-requirements-spec-html`](skills/write-requirements-spec-html) | 顧客の依頼書、議事録のような資料があるとき | 「注文変更の議事録があるので、この内容をもとに要件を整理したい。」 |
| [`extract-requirements`](skills/extract-requirements) | すでにコードやドキュメントがあるプロジェクトのとき | 「すでにあるコードとドキュメントから要件を整理したい。」 |
| [`track-decisions`](skills/track-decisions) | 決定が出たとき、または回答待ちの質問を確認したいとき(ほかのスキルが未決事項をここに登録します) | 「倉庫チームから回答があった。ピッキングは決済の1時間後に始めるって。」/「回答待ちの質問を見せて。」 |
| [`write-business-process-html`](skills/write-business-process-html) | 要件が整理されたあと、画面や API を設計する前に、業務の順序と担当を整理するとき | 「注文キャンセルの業務プロセスを整理したい。」 |

> [!TIP]
> 決定台帳の質問には、画面上でそのまま回答できます。「決定台帳に画面で回答したい」と依頼すると、エージェントがこのコンピューターからだけ接続できるアドレスを案内します。そのアドレスで開いた画面で選択肢を選び、補足を書いて保存したあと、「決定台帳に回答を書いた。反映して」と依頼すると、エージェントが回答を台帳と関連ドキュメントに反映します。

### 設計

作るソフトウェアの種類は問いません。プロジェクトにあるものだけを設計します。利用者が見て操作する画面があれば画面設計を、ほかのプログラムが呼び出すものがあればAPI設計を、リレーショナルデータベースに保存するならデータベース設計を使います。画面はブラウザのページでなくてもよく、APIはHTTPでなくてもかまいません。

必要な設計だけを作ります。順序を決める必要があるなら、アーキテクチャ、データベースとコード定義、共通UI、画面、API、モジュール、環境、運用の順をおすすめします。前のドキュメントが後のドキュメントの根拠になるためです。

| スキル | いつ | こう依頼します |
|---|---|---|
| [`write-system-architecture-html`](skills/write-system-architecture-html) | システムの構成、技術、インフラを決めるとき | 「システムアーキテクチャを設計したい。」 |
| [`write-database-design-html`](skills/write-database-design-html) | 保存するデータを決めるとき | 「データベース設計を始めよう。」 |
| [`write-code-definitions-html`](skills/write-code-definitions-html) | 状態、種別、理由のように値が決まっている一覧が出てきたとき(DB、画面、API が共通で参照します) | 「注文ステータスのコードを定義したい。」 |
| [`define-ui-design`](skills/define-ui-design) | 画面を設計する前に、色、フォント、コンポーネントを決めるとき(画面設計の前に一度だけ) | 「画面の共通デザインを決めたい。」 |
| [`write-screen-design-html`](skills/write-screen-design-html) | 画面ごとに項目、動作、メッセージを決めるとき | 「注文一覧画面を設計したい。」 |
| [`draw-screens-in-design-tool`](skills/draw-screens-in-design-tool) | 画面設計の画面をデザインツールにも描く必要があるとき(該当する場合のみ) | 「この画面たちを Figma に描いて。」 |
| [`write-api-design-html`](skills/write-api-design-html) | 画面や外部システムが呼び出す API を決めるとき | 「注文キャンセル API を設計したい。」 |
| [`write-module-design-html`](skills/write-module-design-html) | プログラムの内部を決めるとき: モジュールの責務、保持するもの、処理の手順、モジュール間の呼び出し | 「注文キャンセルの処理をモジュール単位で設計したい。」 |
| [`write-environment-design-html`](skills/write-environment-design-html) | 環境を実際に構築する前に、リソースごとの設定と構築順序を決めるとき | 「環境構築設計をしたい。」 |
| [`write-operation-scenario-html`](skills/write-operation-scenario-html) | 公開前に、障害、セキュリティインシデント、通常運用の対応を決めるとき | 「障害が起きたときの対応を整理したい。」 |

### テスト

テストのレベルに合ったスキルを使います。仕様書を先に書き、テストを実施したあとに、結果を同じドキュメントに記録します。

| スキル | いつ | こう依頼します |
|---|---|---|
| [`write-unit-test-spec-html`](skills/write-unit-test-spec-html) | 関数やモジュール一つを実装または修正するとき | 「src/order/price.ts の単体テスト仕様書を書いて」 |
| [`write-integration-test-spec-html`](skills/write-integration-test-spec-html) | 画面と API が連携して動くかを確認するとき(画面設計と API 設計のあと) | 「注文変更の結合テスト仕様書を書きたい。」 |
| [`write-system-test-spec-html`](skills/write-system-test-spec-html) | 業務フロー全体と、性能やセキュリティのような非機能項目を確認するとき | 「システムテスト仕様書を準備したい。」 |
| [`write-acceptance-test-spec-html`](skills/write-acceptance-test-spec-html) | 顧客が自分で確認し、受入の判定を残すとき | 「顧客の受入テストを準備したい。」 |

### 進行管理

段階に関係なく、必要なときに使います。

| スキル | いつ | こう依頼します |
|---|---|---|
| [`write-project-plan-html`](skills/write-project-plan-html) | スケジュールと工数を立てるとき(要件の範囲が決まったあと) | 「プロジェクト計画を立てたい。」 |
| [`prepare-meeting-brief`](skills/prepare-meeting-brief) | 顧客やほかのチームとの会議を控えているとき | 「明日の購買チームとの会議の資料を作って」 |
| [`finish-implementation`](skills/finish-implementation) | 実装を任せたとき(別に依頼しなくても、実装が終わると実行されます) | 「注文一覧画面の設計書を読んで実装して。」 |
| [`find-dev-docs`](skills/find-dev-docs) | ドキュメントを探したいとき、または変更の影響を知りたいとき(いつでも) | 「REQ-ORD-002 が変わると、どこに影響する?」 |
| [`upgrade-dev-docs`](skills/upgrade-dev-docs) | プラグインを更新したあと、作成済みのドキュメントを新しいバージョンの基準に合わせたいとき | 「dev-docs が更新された。このプロジェクトのドキュメントを新しいバージョンに合わせて。」 |

### プレビュー

| | | | |
|---|---|---|---|
| <a href="docs/images/requirements-spec.png"><img alt="要件定義書" src="docs/images/requirements-spec.png" width="200"></a><br>要件定義書 | <a href="docs/images/business-process.png"><img alt="業務プロセス" src="docs/images/business-process.png" width="200"></a><br>業務プロセス | <a href="docs/images/system-architecture.png"><img alt="システムアーキテクチャ" src="docs/images/system-architecture.png" width="200"></a><br>システムアーキテクチャ | <a href="docs/images/database-design.png"><img alt="データベース設計" src="docs/images/database-design.png" width="200"></a><br>データベース設計 |
| <a href="docs/images/screen-design.png"><img alt="画面設計" src="docs/images/screen-design.png" width="200"></a><br>画面設計 | <a href="docs/images/project-plan.png"><img alt="プロジェクト計画" src="docs/images/project-plan.png" width="200"></a><br>プロジェクト計画 | <a href="docs/images/unit-test-spec.png"><img alt="単体テスト仕様書" src="docs/images/unit-test-spec.png" width="200"></a><br>単体テスト仕様書 | <a href="docs/images/integration-test-spec.png"><img alt="結合テスト仕様書" src="docs/images/integration-test-spec.png" width="200"></a><br>結合テスト仕様書 |

## 動作の仕組み

エージェントは HTML を手で書きません。資料を読み、ユーザーと内容を決めたうえで `source/` の下に JSON を書くと、スクリプトがその原本から HTML と Markdown を作ります。そのため、二つの形式の内容がずれることはありません。

```mermaid
flowchart LR
    A["コード、既存ドキュメント、<br>ユーザーとの対話"] --> B["エージェント<br>(SKILL.md に従う)"]
    B --> C["source/*.json<br>(原本)"]
    C --> D["render_spec.py"]
    D -- "検査に合格" --> E["HTML<br>閲覧、印刷"]
    D -- "検査に合格" --> F["Markdown<br>リポジトリ、diff"]
    D -. "エラー" .-> B
```

- **原本は一つです。** 修正するときは `source/` だけを直して、もう一度レンダリングします。HTML と Markdown は直接直しません。
- **レンダラーが検査します。** 必須項目が空のとき、存在しない要件やコード値を指しているとき、根拠なしに確定しようとしているときは、ドキュメントを作らず、理由を伝えます。
- **ドキュメントは ID で結び付きます。** 設計は根拠となる要件(`REQ-ORD-002`)を、テストは検証対象を、画面と API はコード定義書のコードセットを指します。要件が変わったときに、影響を受けるドキュメントを探せます。
- **決まっていないことは推測で書きません。** 根拠がなければ未決のままにし、決定台帳(`DEC-004`)に質問として載せます。誰が答えるべきかも一緒に記録されます。
- **個人情報はリポジトリに載せません。** 対話の原文と会議資料は `docs/local/` に置き、バージョン管理から除外します。秘密の値は書かず、保管場所だけを書きます。

## 出力物

ドキュメントは、プロジェクトの `docs/` の下に、ドキュメントの種類ごとのフォルダで作成されます。

```text
docs/
├── index.html            ドキュメント間を移動する最初の画面 (二つを並べて表示可能)
├── INDEX.md              ドキュメント全体の索引 (エージェント用)
├── README.md             文書の読み方と、決定台帳に画面で回答する方法 (人向け)
├── rules/                作業ルール (coding/ の下にコーディング規約)
├── meetings/             議事録 (人同士の会議)
├── requirements/         要件定義書
├── decisions/            決定台帳
├── processes/            業務プロセス
├── design/
│   ├── architecture/     システムアーキテクチャ
│   ├── database/         データベース設計
│   ├── codes/            コード定義書
│   ├── ui/               共通UIデザイン
│   ├── screens/          画面設計
│   ├── api/              API設計
│   ├── modules/          モジュール設計
│   ├── environment/      環境構築設計
│   └── operation/        運用シナリオ
├── test/
│   ├── unit/             単体テスト仕様書
│   ├── integration/      結合テスト仕様書
│   ├── system/           システムテスト仕様書
│   └── acceptance/       受入テスト仕様書
├── plan/                 プロジェクト計画
├── formats/              会社の様式ごとの書き方
└── local/                個人用 (バージョン管理から除外): 対話の原文、会議資料
```

ドキュメントフォルダ一つの構成はすべて同じです。要件定義書を例にすると次のようになります。

```text
docs/requirements/
├── source/               原本の JSON。修正はここだけで行う
│   └── order(ORD)/REQ-ORD-002.json
├── requirements.html     全体をまとめた HTML。検索と印刷用
├── requirements.md       同じ内容の Markdown 上位ドキュメント
└── md/                   項目ごとの Markdown
    └── order(ORD)/REQ-ORD-002.md
```

### プロジェクトに追加されるもの

`docs/` 以下のドキュメントのほかに、プロジェクトに作成または変更されるものは次のとおりです。

| 対象 | 内容 | タイミング |
|---|---|---|
| `.gitignore` | `docs/local/` と `.ai/tmp/` を除外する行を追加します。Subversion では `svn:ignore` プロパティに追加します | プロジェクト設定 |
| `docs/devdocs.json` | ドキュメントの言語と設定した日付を記録します | プロジェクト設定 |
| `.ai/tmp/` | 調査結果など、作業中だけ使う一時ファイルを置きます。バージョン管理から除外されます | プロジェクト設定、その後の作業中 |
| `AGENTS.md` | プロジェクトの事実を追加し、作業ルールとコーディング規約の要約を、印を付けた区間の中に入れます。`CLAUDE.md` があるプロジェクトには、Claude Code も同じファイルを読むように、その中に `@AGENTS.md` の 1 行を入れます | 内容を提示し、ユーザーが承認した後 |
| issue と PR のテンプレート、コミットメッセージの検査(`.githooks/commit-msg`) | 作業ルールで決めた形式で作成します | ユーザーが依頼したとき |

コミットとプッシュは行いません。作成されたファイルをリポジトリに入れるかどうかは、ユーザーが決めます。

### 既存のプロジェクトに導入するとき

進行中のプロジェクトには、そのプロジェクトのやり方があります。エージェントがセッションごとに読む指示ファイル、独自のスキルとルール、フック、テンプレート、ドキュメントです。その上にそのまま導入すると、エージェントは二か所から指示を受け、同じ依頼にどちらが反応するか分からなくなります。そのためプロジェクト設定は、何も変更する前にプロジェクトを点検し、見つかったものごとにユーザーの判断を受けてから進みます。

点検で探すものは次のとおりです。

| 探すもの | 例 |
|---|---|
| スキルが使うフォルダーにすでにあるファイル | `docs/requirements/`、`docs/design/`、`docs/test/` |
| 別の場所にあるドキュメント | `docs/architecture/`、別リポジトリの `docs/design/` |
| エージェントの指示ファイル | `CLAUDE.md`、`AGENTS.md`、`GEMINI.md` |
| プロジェクト独自のスキル、ルール、エージェント定義 | `.claude/skills/`、`.claude/rules/`、`.claude/agents/` |
| フックとほかのプラグイン | プロジェクト設定のフック、有効になっているプラグイン |
| issue と PR のテンプレート | `.github/ISSUE_TEMPLATE/` |
| プロジェクト内の別リポジトリ | `backend/`、`frontend/` |

エージェントがそれぞれを読み、このスキルと重なるのか、干渉するのか、読む資料にすぎないのかを説明します。ユーザーは次のいずれかに決めます。

| 判断 | 意味 |
|---|---|
| 保管 | ファイルを内容はそのままで `docs/archive/` 以下の同じパスへ移動します。使わなくなったものの既定の扱いです。バージョン管理から除外してあるファイルは、コミット対象として現れないよう `docs/local/archive/` へ移動します |
| 削除 | ファイルを削除します。ユーザーが削除を自分で依頼した場合に限ります。バージョン管理中のファイルは履歴から戻せます。管理外のファイルは、もう一度確認を受けてから削除します |
| 引き継ぎ | 今はそのままにし、同じ主題のドキュメントを書くスキルがその内容を出発点にします。移し終えたら保管または削除します |
| そのまま残す | プロジェクトのものとして残します。同じことをするこのプラグインのスキルは、そのプロジェクトでは使いません |
| 停止 | フックやほかのプラグインのように、動作を止める必要があるものです。何をどこで変えるかを案内し、実際に止めるのはユーザーです |

- スキルが使うフォルダーにあるファイルは、保管または削除しないと設定が進みません。それ以外はどの判断でもかまいません。
- 設定ファイル、フック、指示ファイルの内容はスクリプトが書き換えません。移動や削除はユーザーが決めたファイルだけで、バージョン管理中のファイルは履歴が残るように処理します。
- 別リポジトリの中のファイルは、ここからは移動も削除もしません。そのリポジトリを個別に設定するときに整理します。
- 判断は `docs/devdocs.json` に記録され、以後のすべてのセッションに渡されます。何を残したか、どのスキルが何を引き継ぐか、ユーザーがまだ止める必要があるものは何かを、エージェントは把握した状態で始めます。
- コミットとプッシュは行いません。
- 設定していないプロジェクトでは、どのスキルもドキュメントを作成せず、先にプロジェクト設定を行うよう案内します。

## インストール

非公開リポジトリのため、このリポジトリを読める Git の認証情報がコンピューターに保存されている必要があります。GitHub CLI を使う場合は、`gh auth login` の後に `gh auth setup-git` を実行します。

> [!NOTE]
> これらのスキルは Claude Code を基準に作りました。ほかのツールでは、ツールのスキルの扱い方によって、期待とは違う動作をすることがあります。そのような場合は、使用したツールと状況を issue で知らせてください。

<details open>
<summary><b>Claude Code</b></summary>

```text
/plugin marketplace add open-my-dev-com/developer-working-docs-skills
/plugin install dev-docs@developer-working-docs-skills
```

新しいバージョンを取得するには `/plugin marketplace update developer-working-docs-skills` を実行します。

</details>

<details>
<summary><b>Codex</b></summary>

```bash
codex plugin marketplace add open-my-dev-com/developer-working-docs-skills
```

その後、Codex のプラグインディレクトリで `Developer Working Docs Skills` マーケットプレイスを選び、`dev-docs` をインストールします。更新は `codex plugin marketplace upgrade developer-working-docs-skills` で取得します。

</details>

<details>
<summary><b>Antigravity CLI</b></summary>

```bash
agy plugin install https://github.com/open-my-dev-com/developer-working-docs-skills
```

インストール結果は `agy plugin list` で確認し、削除は `agy plugin uninstall dev-docs` で行います。

</details>

<details>
<summary><b>Gemini CLI</b></summary>

Gemini CLI はスキルを一つずつインストールします。リポジトリをダウンロードし、スキルのフォルダごとにインストールコマンドを実行します。

```bash
git clone https://github.com/open-my-dev-com/developer-working-docs-skills.git
for dir in developer-working-docs-skills/skills/*/; do
  gemini skills install https://github.com/open-my-dev-com/developer-working-docs-skills.git --path "skills/$(basename "$dir")"
done
```

ユーザープロファイルではなく現在のプロジェクトにインストールするには、`--scope workspace` を付けます。

</details>

<details>
<summary><b>その他のツール (Cursor など)</b></summary>

リポジトリをダウンロードしたら、ツールがスキルを探す場所にスキルのフォルダをコピーするか、リンクします。プロジェクト単位では `.agents/skills/` を読むツールが多く、ユーザー単位の場所はツールのドキュメントで確認します。

```bash
git clone https://github.com/open-my-dev-com/developer-working-docs-skills.git
mkdir -p .agents/skills
cp -R developer-working-docs-skills/skills/* .agents/skills/
```

</details>

### フック

三つの処理がコーディングツールのフックとして実行されます。これらのスキルを使っていないプロジェクトでは、何もしません。

| フック | 内容 |
|---|---|
| ドキュメントの索引 | セッションの開始時に `docs/INDEX.md` と `docs/index.html` を更新し、索引をエージェントに渡します。`docs/README.md` がなければ一度だけ作成し、その中の「AI に依頼できること」の表(スキルごとの依頼文と、その文書がこのプロジェクトにあるかどうか)を最新に保ちます |
| 編集後の検査 | ドキュメントの `source/` ファイルを編集すると、そのドキュメントの検査を実行し、問題があるときだけエージェントに知らせます |
| 作業記録 | 残すと決めた場合、セッションでのやり取りをターンごとにそのまま `.ai/work-log/` の日付別ファイルに追記します。セッションが突然切れても、次のセッションで以前の発言を確認できます。残すかどうかと保存日数は一度だけ確認します。全体の容量は指定しなければ 50MB までで、超えると古い日付から削除します。個人用で、バージョン管理から除外され、文書の出典としては使われません |

| ツール | 設定 |
|---|---|
| Claude Code | 不要です。フックはプラグインに含まれています |
| Codex | フックはプラグインに含まれています。Codex が一度、確認と信頼を求めるので `/hooks` を実行します |
| Gemini CLI | 下の内容のパスをインストールしたスキルのパスに置き換えて、`.gemini/settings.json` に追加します |
| その他のツール | フックがなくてもスキルは動作します。ドキュメントの索引は依頼したときに更新され、作業記録は残りません |

<details>
<summary>Gemini CLI のフック設定</summary>

```json
{
  "hooks": {
    "SessionStart": [
      { "matcher": "*", "hooks": [
        { "name": "dev-docs-map", "type": "command", "command": "python3 \"<path-to-find-dev-docs>/scripts/devdocs.py\" hook" },
        { "name": "dev-docs-rules-1", "type": "command", "command": "python3 \"<path-to-find-dev-docs>/scripts/devdocs.py\" hook --part rules-1" },
        { "name": "dev-docs-rules-2", "type": "command", "command": "python3 \"<path-to-find-dev-docs>/scripts/devdocs.py\" hook --part rules-2" }
      ] }
    ],
    "BeforeAgent": [
      { "matcher": "*", "hooks": [ { "name": "dev-docs-work-log-user", "type": "command", "command": "python3 \"<path-to-find-dev-docs>/scripts/worklog.py\" hook" } ] }
    ],
    "AfterAgent": [
      { "matcher": "*", "hooks": [ { "name": "dev-docs-work-log-assistant", "type": "command", "command": "python3 \"<path-to-find-dev-docs>/scripts/worklog.py\" hook" } ] }
    ]
  }
}
```

</details>

## 言語

ドキュメントの表の見出しと案内文は 13 言語で出力されます: 英語、韓国語、日本語、中国語(簡体字、繁体字)、スペイン語、フランス語、ドイツ語、ポルトガル語、イタリア語、ロシア語、ベトナム語、インドネシア語。ドキュメントの言語はプロジェクトのセットアップ時に決め、本文はエージェントがその言語で書きます。

> [!TIP]
> 不自然な表現は `skills/<スキル名>/labels/<言語>.json` の該当行を直せば直ります。issue か PR で知らせていただければ反映します。新しい言語も、同じフォルダにファイルを追加するだけです。

## コントリビュート

スキルを修正・追加する方法は [CONTRIBUTING.ja.md](CONTRIBUTING.ja.md) にあります。利用中に見つけた問題や提案は、issue のフォームを選んでお知らせください。セキュリティに関する問題は、先に [SECURITY.ja.md](SECURITY.ja.md) をご覧ください。

## ライセンス

[Apache License 2.0](LICENSE) です。Copyright 2026 JangHyeonHo。同梱の Lucide アイコンは ISC ライセンスです ([NOTICE](NOTICE))。

<h1 align="center">developer-working-docs-skills</h1>

<p align="center">개발자와 AI FDE(Forward Deployed Engineer)를 위해, 소프트웨어 프로젝트의 업무 문서를 저장소 안에서 관리하는 Agent Skills 모음입니다. 요구사항, 설계, 테스트 사양서, 계획, 팀 규칙을 같은 방식으로 쓰고 ID로 관리합니다.</p>

<p align="center">
  <img alt="Agent Skills" src="https://img.shields.io/badge/Agent%20Skills-SKILL.md-0b6b5d">
  <img alt="Claude Code plugin" src="https://img.shields.io/badge/Claude%20Code-plugin-d97757">
  <img alt="Codex plugin" src="https://img.shields.io/badge/Codex-plugin-412991">
  <img alt="Antigravity plugin" src="https://img.shields.io/badge/Antigravity-plugin-4285f4">
  <img alt="Python 3.9+, standard library only" src="https://img.shields.io/badge/Python%203.9%2B-stdlib%20only-3776ab?logo=python&logoColor=white">
  <img alt="13 languages" src="https://img.shields.io/badge/output-13%20languages-5d6b78">
</p>

<p align="center"><a href="README.md">English</a> · 한국어 · <a href="README.ja.md">日本語</a></p>

<p align="center">
  <img alt="요구사항, 설계, 테스트 사양서, 진행 관리로 이어지는 문서의 흐름" src="docs/images/hero.ko.png" width="820">
</p>

## 목차

- [필요한 것](#필요한-것)
- [빠른 시작](#빠른-시작)
- [스킬](#스킬)
- [동작 방식](#동작-방식)
- [출력물](#출력물)
- [설치](#설치)
- [언어](#언어)
- [기여](#기여)

## 필요한 것

모든 스킬이 Python 스크립트로 문서를 활용하므로 Python 3.9 이상이 필요합니다. 표준 라이브러리만 쓰므로 따로 설치할 패키지는 없습니다.

1. 설치되어 있는지 확인합니다.

   ```bash
   python3 --version      # Windows: python --version 또는 py -3 --version
   ```

2. `Python 3.9` 이상이 나오지 않으면 설치합니다.

   | 운영체제 | 설치 |
   |---|---|
   | Windows | [python.org/downloads](https://www.python.org/downloads/)에서 설치 파일을 받아 실행하고, 첫 화면의 "Add python.exe to PATH"를 선택합니다 |
   | macOS | `brew install python` 또는 [python.org/downloads](https://www.python.org/downloads/) |
   | Ubuntu, Debian | `sudo apt install python3` |

3. 터미널을 새로 열고 1번을 다시 실행해 버전이 나오는지 확인합니다.

## 빠른 시작

<p align="center">
  <img alt="사용자의 요청, 에이전트가 하는 일, 저장소에 남는 것을 네 가지 예로 보여 주는 그림" src="docs/images/flow.ko.png" width="820">
</p>

### 1. 플러그인 설치

Claude Code 기준입니다. 다른 도구는 [설치](#설치)를 봅니다.

```text
/plugin marketplace add open-my-dev-com/developer-working-docs-skills
/plugin install dev-docs@developer-working-docs-skills
```

### 2. 프로젝트 세팅

프로젝트마다 한 번 실행합니다. 스킬 이름으로 직접 부르거나 말로 요청합니다.

```text
/dev-docs:init-dev-docs
```

```text
이 프로젝트를 토대로 dev-docs 스킬을 활용해서 문서를 만들어 줘.
```

개인용 폴더를 버전 관리에서 제외하고, 문서 언어를 기록하고, 프로젝트에 이미 있는 것을 조사한 뒤 어떤 문서를 어떤 순서로 만들지 제안합니다. 이후의 진행은 프로젝트 상황에 따라 다릅니다.

### 3-A. 새로 시작하는 프로젝트

요구사항부터 차례로 만듭니다. 처음부터 자세히 말할 필요는 없습니다. 하고 싶은 것을 말하면 스킬이 필요한 것을 물어 가며 진행합니다.

```text
/dev-docs:define-working-rules
브랜치 이름과 커밋 메시지 규칙을 정하고 싶어.

/dev-docs:discuss-requirements
고객이 이런 내용으로 요구사항을 보내왔어. 한번 내용 확인해볼 수 있을까?
주문 변경의 회의록이 있는데 이 내용을 바탕으로 요구사항을 정리하고 싶어.

주문 취소 업무 프로세스를 정리하고 싶어.
시스템 아키텍처를 설계하고 싶어.
데이터베이스 설계를 시작하자.
주문 목록 화면을 설계하고 싶어.
```

### 3-B. 이미 진행 중인 프로젝트

기존 코드와 문서의 내용을 먼저 요구사항으로 정리합니다.

```text
/dev-docs:extract-requirements
이미 만들어진 코드와 문서에서 요구사항을 정리하고 싶어.

어떤 요구사항에도 연결되지 않은 파일을 보여 줘
코드에서 읽은 요구사항 중 확인이 필요한 것을 정리해 줘
```

코드에서 읽은 내용은 사용자가 의도한 동작이라고 확인하기 전까지 검토 전 상태로 남습니다. 요구사항이 갖춰지면 3-A와 같은 방식으로 설계와 테스트 문서를 이어 갑니다.

### 4. 일하는 중에

```text
배송지 변경은 어떻게 결정됐고, 이유가 뭐였지?
REQ-ORD-002가 바뀌면 어디가 영향을 받아?
구매팀과의 내일 회의 자료를 만들어 줘
src/order/price.ts의 유닛 테스트 사양서를 작성해 줘
IT-ORDR에 만료된 카드 케이스를 추가해 줘
주문 목록 화면 설계서를 읽고 구현해 줘.
```

스킬은 요청 내용에 따라 선택됩니다. 직접 부를 때는 `/dev-docs:<스킬명>`을 입력합니다.

### 5. 플러그인을 업데이트한 뒤에

플러그인이 새 버전으로 바뀌어도 이미 만들어 둔 문서는 저절로 바뀌지 않습니다. 세션을 시작할 때 "문서가 이전 버전 기준으로 되어 있다"는 안내가 나오면 이렇게 요청합니다.

```text
dev-docs가 업데이트됐어. 이 프로젝트 문서를 새 버전에 맞춰 줘.
```

직접 부를 때는 `/dev-docs:upgrade-dev-docs`입니다. 에이전트가 그 사이 버전들의 변경 내용과 새 버전의 검사를 바탕으로 할 일 목록을 만들고, 이 프로젝트에서 무엇이 해당하는지 알려 줍니다. 이전 기준에서는 요구하지 않아 비어 있던 내용(질문의 배경, 업무 요구사항 등)을 사용자와 함께 채운 뒤, 모든 문서를 새 버전으로 다시 만들고 버전을 기록합니다. 미뤄 둔 항목은 이유와 함께 기록에 남습니다. 커밋은 하지 않습니다.

> [!NOTE]
> 이 스킬들은 아직 보완하고 있습니다. 사용 중에 문제가 있거나 기대와 다르게 동작하면 [이슈](https://github.com/open-my-dev-com/developer-working-docs-skills/issues/new/choose)로 알려 주세요.

## 스킬

반드시 실행해야 하는 것은 프로젝트 세팅(`init-dev-docs`) 하나입니다. 나머지는 필요한 문서가 생겼을 때 그 문서의 스킬만 씁니다. 다른 문서가 모두 요구사항을 근거로 삼으므로, 요구사항을 먼저 만드는 순서를 권장합니다.

아래 표는 상황별로 어떤 요청을 하면 어떤 스킬이 쓰이는지 정리한 것입니다. 요청 문구는 예시이며, 같은 뜻이면 다르게 말해도 됩니다. 스킬마다 자세한 절차와 규칙은 각 폴더의 `SKILL.md`에 있습니다.

### 준비

프로젝트 세팅은 필수이고, 나머지 셋은 해당하는 경우에만 씁니다.

| 스킬 | 언제 | 이렇게 요청합니다 |
|---|---|---|
| [`init-dev-docs`](skills/init-dev-docs) | 프로젝트에서 처음 쓸 때 (필수, 한 번) | "이 프로젝트를 토대로 dev-docs 스킬을 활용해서 문서를 만들어 줘." |
| [`define-working-rules`](skills/define-working-rules) | 브랜치, 커밋, 리뷰 방식이나 팀 도구 사용 범위를 정해 두고 싶을 때 (선택) | "브랜치 이름과 커밋 메시지 규칙을 정하고 싶어." |
| [`define-coding-rules`](skills/define-coding-rules) | 구현을 시작하기 전에 코드 작성 규칙과 검사 명령을 정해 두고 싶을 때 (선택) | "코딩 규칙을 정하고 싶어." |
| [`adopt-company-format`](skills/adopt-company-format) | 고객이나 회사가 정한 문서 양식으로 제출해야 할 때 (해당할 때만) | "요구사항 정의서를 이 엑셀 양식으로 내야 해." |

### 요구사항

출발점은 가진 자료에 따라 셋 중 하나입니다. 이후의 설계와 테스트는 합의된 요구사항을 근거로 삼습니다.

| 스킬 | 언제 | 이렇게 요청합니다 |
|---|---|---|
| [`discuss-requirements`](skills/discuss-requirements) | 아직 정리된 자료가 없고, 대화로 요구사항을 정해 가야 할 때 | "주문 변경 요구사항을 정리하고 싶어." |
| [`write-requirements-spec-html`](skills/write-requirements-spec-html) | 고객의 요청서나 회의록 같은 자료가 있을 때 | "주문 변경의 회의록이 있는데 이 내용을 바탕으로 요구사항을 정리하고 싶어." |
| [`extract-requirements`](skills/extract-requirements) | 이미 만들어진 코드나 문서가 있는 프로젝트일 때 | "이미 만들어진 코드와 문서에서 요구사항을 정리하고 싶어." |
| [`track-decisions`](skills/track-decisions) | 결정이 났거나, 답을 기다리는 질문을 확인하고 싶을 때 (다른 스킬이 미정 사항을 여기에 등록합니다) | "창고팀이 답을 줬어. 피킹은 결제 1시간 뒤에 시작한대." / "답을 기다리는 질문을 보여 줘." |
| [`write-business-process-html`](skills/write-business-process-html) | 요구사항이 정리된 뒤, 화면이나 API를 설계하기 전에 업무의 순서와 담당을 정리할 때 | "주문 취소 업무 프로세스를 정리하고 싶어." |

> [!TIP]
> 결정 대장의 질문은 화면에서 바로 답할 수 있습니다. "결정 대장에 화면에서 답하고 싶어"라고 요청하면 에이전트가 이 컴퓨터에서만 접속되는 주소를 알려 줍니다. 그 주소로 연 화면에서 선택지를 고르고 의견을 적어 저장한 뒤, "결정 대장에 답 적었어. 반영해 줘"라고 하면 에이전트가 답을 대장과 관련 문서에 반영합니다.

### 설계

만드는 소프트웨어의 종류를 가리지 않습니다. 프로젝트에 있는 것만 설계합니다. 사용자가 보고 조작하는 화면이 있으면 화면 설계를, 다른 프로그램이 호출하는 것이 있으면 API 설계를, 관계형 데이터베이스에 저장하면 데이터베이스 설계를 씁니다. 화면은 브라우저 페이지가 아니어도 되고, API는 HTTP가 아니어도 됩니다.

필요한 설계만 만듭니다. 순서를 정해야 한다면 아키텍처, 데이터베이스와 코드 정의, 공통 UI, 화면, API, 모듈, 환경, 운영 순서를 권장합니다. 앞의 문서가 뒤의 문서의 근거가 되기 때문입니다.

| 스킬 | 언제 | 이렇게 요청합니다 |
|---|---|---|
| [`write-system-architecture-html`](skills/write-system-architecture-html) | 시스템의 구성과 기술, 인프라를 정할 때 | "시스템 아키텍처를 설계하고 싶어." |
| [`write-database-design-html`](skills/write-database-design-html) | 저장할 데이터를 정할 때 | "데이터베이스 설계를 시작하자." |
| [`write-code-definitions-html`](skills/write-code-definitions-html) | 상태, 종류, 사유처럼 값이 정해진 목록이 나올 때 (DB, 화면, API가 함께 참조) | "주문 상태 코드를 정의하고 싶어." |
| [`define-ui-design`](skills/define-ui-design) | 화면을 설계하기 전에 색, 글꼴, 컴포넌트를 정할 때 (화면 설계 전에 한 번) | "화면 공통 디자인을 정하고 싶어." |
| [`write-screen-design-html`](skills/write-screen-design-html) | 화면마다 항목, 동작, 메시지를 정할 때 | "주문 목록 화면을 설계하고 싶어." |
| [`draw-screens-in-design-tool`](skills/draw-screens-in-design-tool) | 화면 설계의 화면을 디자인 도구에도 그려야 할 때 (해당할 때만) | "이 화면들을 Figma에 그려 줘." |
| [`write-api-design-html`](skills/write-api-design-html) | 화면이나 외부 시스템이 호출할 API를 정할 때 | "주문 취소 API를 설계하고 싶어." |
| [`write-module-design-html`](skills/write-module-design-html) | 프로그램 안쪽을 정할 때: 모듈의 책임, 기억하는 것, 처리 단계, 모듈 사이의 호출 | "주문 취소 처리를 모듈 단위로 설계하고 싶어." |
| [`write-environment-design-html`](skills/write-environment-design-html) | 환경을 실제로 구축하기 전에 자원별 설정과 구축 순서를 정할 때 | "환경 구축 설계를 하고 싶어." |
| [`write-operation-scenario-html`](skills/write-operation-scenario-html) | 오픈 전에 장애, 보안 사고, 평소 운영의 대응을 정할 때 | "장애가 났을 때의 대응을 정리하고 싶어." |

### 테스트

테스트 수준에 맞는 스킬을 씁니다. 사양서를 먼저 쓰고, 테스트를 실시한 뒤 결과를 같은 문서에 기록합니다.

| 스킬 | 언제 | 이렇게 요청합니다 |
|---|---|---|
| [`write-unit-test-spec-html`](skills/write-unit-test-spec-html) | 함수나 모듈 하나를 구현하거나 고칠 때 | "src/order/price.ts의 유닛 테스트 사양서를 작성해 줘." |
| [`write-integration-test-spec-html`](skills/write-integration-test-spec-html) | 화면과 API가 맞물려 동작하는지 확인할 때 (화면, API 설계 뒤) | "주문 변경의 결합 테스트 사양서를 작성하고 싶어." |
| [`write-system-test-spec-html`](skills/write-system-test-spec-html) | 업무 흐름 전체와 성능, 보안 같은 비기능 항목을 확인할 때 | "시스템 테스트 사양서를 준비하고 싶어." |
| [`write-acceptance-test-spec-html`](skills/write-acceptance-test-spec-html) | 고객이 직접 확인하고 인수 판정을 남길 때 | "고객 인수 테스트를 준비하고 싶어." |

### 진행 관리

단계와 상관없이 필요할 때 씁니다.

| 스킬 | 언제 | 이렇게 요청합니다 |
|---|---|---|
| [`write-project-plan-html`](skills/write-project-plan-html) | 일정과 공수를 세워야 할 때 (요구사항의 범위가 잡힌 뒤) | "프로젝트 계획을 세우고 싶어." |
| [`prepare-meeting-brief`](skills/prepare-meeting-brief) | 고객이나 다른 팀과의 회의를 앞두고 있을 때 | "구매팀과의 내일 회의 자료를 만들어 줘." |
| [`finish-implementation`](skills/finish-implementation) | 구현을 맡겼을 때 (따로 요청하지 않아도 구현이 끝나면 실행됩니다) | "주문 목록 화면 설계서를 읽고 구현해 줘." |
| [`find-dev-docs`](skills/find-dev-docs) | 문서를 찾거나, 변경의 영향을 알고 싶을 때 (언제든) | "REQ-ORD-002가 바뀌면 어디가 영향을 받아?" |
| [`upgrade-dev-docs`](skills/upgrade-dev-docs) | 플러그인을 업데이트한 뒤, 이미 만든 문서를 새 버전의 기준에 맞추고 싶을 때 | "dev-docs가 업데이트됐어. 이 프로젝트 문서를 새 버전에 맞춰 줘." |

### 미리보기

| | | | |
|---|---|---|---|
| <a href="docs/images/requirements-spec.png"><img alt="요구사항 정의서" src="docs/images/requirements-spec.png" width="200"></a><br>요구사항 정의서 | <a href="docs/images/business-process.png"><img alt="업무 프로세스" src="docs/images/business-process.png" width="200"></a><br>업무 프로세스 | <a href="docs/images/system-architecture.png"><img alt="시스템 아키텍처" src="docs/images/system-architecture.png" width="200"></a><br>시스템 아키텍처 | <a href="docs/images/database-design.png"><img alt="데이터베이스 설계" src="docs/images/database-design.png" width="200"></a><br>데이터베이스 설계 |
| <a href="docs/images/screen-design.png"><img alt="화면 설계" src="docs/images/screen-design.png" width="200"></a><br>화면 설계 | <a href="docs/images/project-plan.png"><img alt="프로젝트 계획" src="docs/images/project-plan.png" width="200"></a><br>프로젝트 계획 | <a href="docs/images/unit-test-spec.png"><img alt="유닛 테스트 사양서" src="docs/images/unit-test-spec.png" width="200"></a><br>유닛 테스트 사양서 | <a href="docs/images/integration-test-spec.png"><img alt="결합 테스트 사양서" src="docs/images/integration-test-spec.png" width="200"></a><br>결합 테스트 사양서 |

## 동작 방식

에이전트는 HTML을 손으로 쓰지 않습니다. 자료를 읽고 사용자와 내용을 정한 뒤 `source/` 아래에 JSON을 쓰면, 스크립트가 그 원본에서 HTML과 Markdown을 만듭니다. 그래서 두 형식의 내용이 어긋나지 않습니다.

```mermaid
flowchart LR
    A["코드, 기존 문서,<br>사용자와의 대화"] --> B["에이전트<br>(SKILL.md 준수)"]
    B --> C["source/*.json<br>(원본)"]
    C --> D["render_spec.py"]
    D -- "검사 통과" --> E["HTML<br>읽기, 인쇄"]
    D -- "검사 통과" --> F["Markdown<br>저장소, diff"]
    D -. "오류" .-> B
```

- **원본은 하나입니다.** 고칠 때는 `source/`만 고치고 다시 렌더링합니다. HTML과 Markdown은 직접 고치지 않습니다.
- **렌더러가 검사합니다.** 필수 항목이 비었거나, 존재하지 않는 요구사항이나 코드 값을 참조하거나, 근거 없이 확정하려 하면 문서를 생성하지 않고 이유를 알려 줍니다.
- **문서는 ID로 연결됩니다.** 설계는 근거가 되는 요구사항(`REQ-ORD-002`)을, 테스트는 검증 대상을, 화면과 API는 코드 정의서의 코드 집합을 참조합니다. 요구사항이 바뀌면 영향받는 문서를 찾을 수 있습니다.
- **정해지지 않은 내용은 임의로 작성하지 않습니다.** 근거가 없으면 미정으로 두고 결정 대장(`DEC-004`)에 질문으로 등록합니다. 누가 답해야 하는지와 함께 기록됩니다.
- **개인 정보는 저장소에 올리지 않습니다.** 대화 원문과 회의 자료는 `docs/local/`에 두고 버전 관리에서 제외합니다. 비밀 값은 적지 않고 보관 위치만 적습니다.

## 출력물

문서는 프로젝트의 `docs/` 아래에 문서 종류별 폴더로 작성됩니다.

```text
docs/
├── index.html            문서 사이를 오가는 첫 화면 (두 문서를 나란히 볼 수 있음)
├── INDEX.md              문서 전체의 색인 (에이전트용)
├── README.md             문서를 보는 방법과 결정 대장에 화면에서 답하는 방법 (사람용)
├── rules/                작업 규칙 (coding/ 아래에 코딩 규칙)
├── meetings/             회의록 (사람 사이의 회의)
├── requirements/         요구사항 정의서
├── decisions/            결정 대장
├── processes/            업무 프로세스
├── design/
│   ├── architecture/     시스템 아키텍처
│   ├── database/         데이터베이스 설계
│   ├── codes/            코드 정의서
│   ├── ui/               공통 UI 디자인
│   ├── screens/          화면 설계
│   ├── api/              API 설계
│   ├── modules/          모듈 설계
│   ├── environment/      환경 구축 설계
│   └── operation/        운영 시나리오
├── test/
│   ├── unit/             유닛 테스트 사양서
│   ├── integration/      결합 테스트 사양서
│   ├── system/           시스템 테스트 사양서
│   └── acceptance/       인수 테스트 사양서
├── plan/                 프로젝트 계획
├── formats/              회사 양식별 작성 방법
└── local/                개인용 (버전 관리 제외): 대화 원문, 회의 자료
```

문서 폴더 하나의 구성은 모두 같습니다. 요구사항 정의서를 예로 들면 다음과 같습니다.

```text
docs/requirements/
├── source/               원본 JSON. 수정은 여기서만
│   └── order(ORD)/REQ-ORD-002.json
├── requirements.html     전체를 담은 HTML. 검색과 인쇄
├── requirements.md       같은 내용의 Markdown 상위 문서
└── md/                   항목별 Markdown
    └── order(ORD)/REQ-ORD-002.md
```

### 프로젝트에 추가되는 것

`docs/` 아래의 문서 외에 프로젝트에 생기거나 바뀌는 것은 다음과 같습니다.

| 대상 | 내용 | 시점 |
|---|---|---|
| `.gitignore` | `docs/local/`과 `.ai/tmp/`을 제외하는 줄을 추가합니다. Subversion에서는 `svn:ignore` 속성에 추가합니다 | 프로젝트 세팅 |
| `docs/devdocs.json` | 문서 언어와 세팅한 날짜를 기록합니다 | 프로젝트 세팅 |
| `.ai/tmp/` | 조사 결과처럼 작업 중에만 쓰는 임시 파일을 둡니다. 버전 관리에서 제외됩니다 | 프로젝트 세팅, 이후 작업 중 |
| `AGENTS.md` | 프로젝트 사실을 추가하고, 작업 규칙과 코딩 규칙의 요약을 표시된 구간 안에 넣습니다. `CLAUDE.md`가 있는 프로젝트에는 Claude Code도 같은 파일을 읽도록 그 안에 `@AGENTS.md` 한 줄을 넣습니다 | 내용을 보여 주고 사용자가 승인한 뒤 |
| 이슈와 PR 템플릿, 커밋 메시지 검사(`.githooks/commit-msg`) | 작업 규칙에서 정한 형식대로 만듭니다 | 사용자가 요청할 때 |

커밋과 푸시는 하지 않습니다. 만들어진 파일을 저장소에 올릴지는 사용자가 정합니다.

### 기존 프로젝트에 도입할 때

이미 진행 중인 프로젝트에는 그 프로젝트의 방식이 있습니다. 에이전트가 세션마다 읽는 지시 파일, 자체 스킬과 규칙, 훅, 템플릿, 문서가 그것입니다. 그 위에 그대로 설치하면 에이전트가 두 곳에서 지시를 받고, 같은 요청에 어느 쪽이 반응할지 알 수 없게 됩니다. 그래서 프로젝트 세팅은 아무것도 바꾸기 전에 프로젝트를 먼저 점검하고, 찾은 것마다 사용자의 결정을 받은 뒤에 진행합니다.

점검이 찾는 것은 다음과 같습니다.

| 찾는 것 | 예 |
|---|---|
| 스킬이 쓰는 폴더에 이미 있는 파일 | `docs/requirements/`, `docs/design/`, `docs/test/` |
| 다른 위치의 문서 | `docs/architecture/`, 다른 저장소의 `docs/design/` |
| 에이전트 지시 파일 | `CLAUDE.md`, `AGENTS.md`, `GEMINI.md` |
| 프로젝트 자체의 스킬, 규칙, 에이전트 정의 | `.claude/skills/`, `.claude/rules/`, `.claude/agents/` |
| 훅과 다른 플러그인 | 프로젝트 설정의 훅, 켜져 있는 플러그인 |
| 이슈와 PR 템플릿 | `.github/ISSUE_TEMPLATE/` |
| 프로젝트 안의 다른 저장소 | `backend/`, `frontend/` |

에이전트가 각각을 읽고 이 스킬들과 겹치는지, 간섭하는지, 읽을 자료일 뿐인지를 설명하면, 사용자가 다음 중 하나로 정합니다.

| 결정 | 뜻 |
|---|---|
| 보관 | 파일을 내용 그대로 `docs/archive/` 아래의 같은 경로로 옮깁니다. 더 쓰지 않는 것의 기본 처리입니다. 버전 관리에서 제외해 둔 파일은 커밋 대상으로 드러나지 않도록 `docs/local/archive/`로 옮깁니다 |
| 제거 | 파일을 삭제합니다. 사용자가 제거를 직접 요청한 경우에만 합니다. 버전 관리 중인 파일은 이력에서 되살릴 수 있고, 버전 관리 밖의 파일은 한 번 더 확인을 받은 뒤에 지웁니다 |
| 넘겨받기 | 지금은 그대로 두고, 같은 주제의 문서를 쓰는 스킬이 그 내용을 출발점으로 삼습니다. 옮겨 담은 뒤에 보관하거나 제거합니다 |
| 그대로 두기 | 프로젝트의 것으로 남깁니다. 같은 일을 하는 이 플러그인의 스킬은 그 프로젝트에서 쓰지 않습니다 |
| 끄기 | 훅이나 다른 플러그인처럼 동작을 멈춰야 하는 것입니다. 무엇을 어디서 바꿔야 하는지 안내하고, 실제로 끄는 것은 사용자가 합니다 |

- 스킬이 쓰는 폴더에 있는 파일은 보관하거나 제거해야 세팅이 진행됩니다. 나머지는 어느 결정이든 됩니다.
- 설정 파일, 훅, 지시 파일의 내용은 스크립트가 고치지 않습니다. 옮기거나 지우는 것은 사용자가 정한 파일뿐이고, 버전 관리 중인 파일은 이력이 유지되도록 처리합니다.
- 다른 저장소 안의 파일은 여기서 옮기거나 지우지 않습니다. 그 저장소를 따로 세팅할 때 정리합니다.
- 결정은 `docs/devdocs.json`에 기록되고, 이후의 모든 세션에 전달됩니다. 무엇을 남겼는지, 어느 스킬이 무엇을 넘겨받을지, 사용자가 아직 꺼야 하는 것이 무엇인지 에이전트가 알고 시작합니다.
- 커밋과 푸시는 하지 않습니다.
- 세팅하지 않은 프로젝트에서는 어떤 스킬도 문서를 만들지 않고 프로젝트 세팅부터 하도록 안내합니다.

## 설치

비공개 저장소이므로, 이 저장소를 읽을 수 있는 Git 자격 증명이 컴퓨터에 저장되어 있어야 합니다. GitHub CLI를 쓴다면 `gh auth login` 뒤에 `gh auth setup-git`을 실행합니다.

> [!NOTE]
> 이 스킬들은 Claude Code를 기준으로 만들었습니다. 다른 도구에서는 도구의 스킬 처리 방식에 따라 기대와 다르게 동작할 수 있습니다. 그런 경우를 만나면 사용한 도구와 상황을 이슈로 알려 주세요.

<details open>
<summary><b>Claude Code</b></summary>

```text
/plugin marketplace add open-my-dev-com/developer-working-docs-skills
/plugin install dev-docs@developer-working-docs-skills
```

새 버전을 받으려면 `/plugin marketplace update developer-working-docs-skills`를 실행합니다.

</details>

<details>
<summary><b>Codex</b></summary>

```bash
codex plugin marketplace add open-my-dev-com/developer-working-docs-skills
```

그다음 Codex의 플러그인 디렉터리에서 `Developer Working Docs Skills` 마켓플레이스를 선택하고 `dev-docs`를 설치합니다. 업데이트는 `codex plugin marketplace upgrade developer-working-docs-skills`로 받습니다.

</details>

<details>
<summary><b>Antigravity CLI</b></summary>

```bash
agy plugin install https://github.com/open-my-dev-com/developer-working-docs-skills
```

설치 결과는 `agy plugin list`로 확인하고, 제거는 `agy plugin uninstall dev-docs`로 합니다.

</details>

<details>
<summary><b>Gemini CLI</b></summary>

Gemini CLI는 스킬을 하나씩 설치합니다. 저장소를 내려받아 스킬 폴더마다 설치 명령을 실행합니다.

```bash
git clone https://github.com/open-my-dev-com/developer-working-docs-skills.git
for dir in developer-working-docs-skills/skills/*/; do
  gemini skills install https://github.com/open-my-dev-com/developer-working-docs-skills.git --path "skills/$(basename "$dir")"
done
```

사용자 프로필이 아니라 현재 프로젝트에 설치하려면 `--scope workspace`를 붙입니다.

</details>

<details>
<summary><b>그 밖의 도구 (Cursor 등)</b></summary>

저장소를 내려받은 뒤, 도구가 스킬을 찾는 위치에 스킬 폴더를 복사하거나 링크합니다. 프로젝트 단위로는 `.agents/skills/`를 읽는 도구가 많고, 사용자 단위 위치는 도구 문서에서 확인합니다.

```bash
git clone https://github.com/open-my-dev-com/developer-working-docs-skills.git
mkdir -p .agents/skills
cp -R developer-working-docs-skills/skills/* .agents/skills/
```

</details>

### 훅

세 가지가 코딩 도구의 훅으로 실행됩니다. 이 스킬들을 쓰지 않는 프로젝트에서는 아무것도 하지 않습니다.

| 훅 | 하는 일 |
|---|---|
| 문서 색인 | 세션을 시작할 때 `docs/INDEX.md`와 `docs/index.html`을 갱신하고, 색인을 에이전트에게 전달합니다. `docs/README.md`가 없으면 한 번 만들고, 그 안의 "AI에게 요청할 수 있는 일" 표(스킬마다 요청 문장과 이 프로젝트에 그 문서가 있는지)를 최신으로 유지합니다 |
| 수정 후 검사 | 문서의 `source/` 파일을 수정하면 그 문서의 검사를 실행하고, 문제가 있을 때만 에이전트에게 알립니다 |
| 작업 기록 | 남기기로 정한 경우, 세션에서 주고받은 말을 턴마다 그대로 `.ai/work-log/`에 날짜별 파일로 덧붙입니다. 세션이 갑자기 끊겨도 다음 세션에서 이전에 한 말을 찾아볼 수 있습니다. 남길지와 며칠 보관할지는 한 번 묻습니다. 전체 용량은 따로 정하지 않으면 50MB까지이고, 넘으면 오래된 날짜부터 지웁니다. 개인용이며 버전 관리에서 제외되고, 문서의 출처로 쓰이지 않습니다 |

| 도구 | 설정 |
|---|---|
| Claude Code | 필요 없습니다. 훅이 플러그인에 포함되어 있습니다 |
| Codex | 훅이 플러그인에 포함되어 있습니다. Codex가 한 번 검토와 신뢰를 요청하므로 `/hooks`를 실행합니다 |
| Gemini CLI | 아래 내용을 설치된 스킬의 경로로 바꿔 `.gemini/settings.json`에 추가합니다 |
| 그 밖의 도구 | 훅 없이도 스킬은 동작합니다. 문서 색인은 요청할 때 갱신되고, 작업 기록은 남지 않습니다 |

<details>
<summary>Gemini CLI 훅 설정</summary>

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

## 언어

문서의 표 제목과 안내 문구는 13개 언어로 나옵니다: 영어, 한국어, 일본어, 중국어(간체, 번체), 스페인어, 프랑스어, 독일어, 포르투갈어, 이탈리아어, 러시아어, 베트남어, 인도네시아어. 문서 언어는 프로젝트 세팅 때 정하고, 문서 본문은 에이전트가 그 언어로 씁니다.

> [!TIP]
> 어색한 표현은 `skills/<스킬명>/labels/<언어>.json`에서 해당 줄을 고치면 되고, 이슈나 PR로 알려 주시면 반영합니다. 새 언어도 같은 폴더에 파일을 추가하면 됩니다.

## 기여

스킬을 고치거나 추가하는 방법은 [CONTRIBUTING.ko.md](CONTRIBUTING.ko.md)에 있습니다. 사용 중에 생긴 문제나 제안은 이슈 양식을 골라 알려 주세요. 보안과 관련된 문제는 [SECURITY.ko.md](SECURITY.ko.md)를 먼저 봅니다.

## 라이선스

[Apache License 2.0](LICENSE)입니다. Copyright 2026 JangHyeonHo. 함께 들어 있는 Lucide 아이콘은 ISC 라이선스입니다([NOTICE](NOTICE)).

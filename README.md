# Avatar Studio for Codex

**캐릭터 원화부터 3D 아바타까지.** 한영 원화 시트 10종과 오프라인 편집기를 무료로 제공합니다. 시트 편집기는 Chrome 또는 Edge에서 별도 설치 없이 열 수 있습니다. **3D 아바타 제작에는 Codex와 Avatar Studio 스킬, Blender가 필요합니다.**

**From character sheets to 3D avatars.** Get 10 free Korean–English templates and an offline sheet editor. The editor runs in Chrome or Edge with no extra installation. **Building a 3D avatar requires Codex, the Avatar Studio skill and Blender.**

[**한영 원화 시트 10종 다운로드 · Download 10 bilingual templates (ZIP)**](https://raw.githubusercontent.com/ListenJae/codex-avatar-studio/main/templates/Avatar-Studio-Sheets.zip)

[인쇄용 A3 PDF · Printable A3 PDF](https://raw.githubusercontent.com/ListenJae/codex-avatar-studio/main/templates/Avatar-Studio-Sheets.pdf) · [작성법 · Instructions](templates/README.md) · [완성 예시 · Example](templates/preview.png)

[한국어로 시작하기](#ko) · [Get started in English](#en) · [도구 안내 · Guides](#guides) · [라이선스 · Licenses](#licenses) · [소개 문구 · Share](docs/share.md)

## 원화 시트 · Character sheets

ZIP을 풀면 `sheets.html`이 있습니다. 브라우저에서 열어 그림을 넣거나 PSD·PNG·SVG를 그림 앱에서 사용하세요. 시트마다 한글과 영어가 함께 적혀 있습니다. **작업 저장**을 누르면 여러 장을 JSON 한 파일로 보관하고 나중에 이어서 편집할 수 있습니다. 이미 있는 원화도 그대로 쓸 수 있습니다.

Extract the ZIP and open **`sheets.html`** to place images locally, or use the PSD, PNG or SVG files in your drawing app. Every sheet includes Korean and English labels. Choose **Save project** to keep all pages in one local JSON file for later editing. You can also start with existing artwork.

| 원화 · Reference | 시트 · Sheets |
| --- | --- |
| 얼굴과 머리 · Face and hair | 01 얼굴 / Face · 02 두상 / Head structure · 03 헤어 / Hair |
| 몸과 의상 · Body and clothing | 04 체형과 기본복 / Base outfit · 05 완성 착장 / Turnaround · 06 의상 분해 / Layers |
| 표정과 소품 · Expression and props | 07 눈과 입 / Eyes and mouth · 08 장식과 소품 / Accessories and props |
| 손과 동작 · Hands and motion | 09 손과 제스처 / Hands and gestures · 10 가동과 소재 / Motion and materials |

[![장식과 소품 시트 작성 예시. 가상의 핀을 착용 위치, 두께, 순서와 재질로 나눠 봅니다. / A filled accessory sheet showing a fictional pin, its placement, thickness, assembly and materials.](templates/preview.png)](templates/README.md)

<a id="ko"></a>

## 한국어로 시작하기

### 3D 아바타 제작 준비

Blender를 설치하고 Codex에 아래와 같이 스킬 설치를 요청하세요. 이 스킬은 같은 각도에서 원화와 렌더를 비교하며 얼굴, 헤어, 손, 의상과 동작을 다듬고 방송용 GLB를 검수합니다.

```text
$skill-installer https://github.com/ListenJae/codex-avatar-studio/tree/main/skills/avatar-studio 에 있는 스킬을 설치해 줘.
```

또는 [avatar-studio](skills/avatar-studio) 폴더 전체를 개인 Codex 스킬 폴더에 복사합니다. 기본 위치는 `~/.codex/skills`입니다. 설치한 스킬에서 [시트 편집기](skills/avatar-studio/assets/sheets.html)를 바로 열 수도 있습니다. 완성한 그림을 첨부하거나 폴더 경로를 지정합니다.

```text
$avatar-studio ./sheets의 원화를 보고 새 전신 캐릭터를 만들어 줘.
먼저 머리카락을 숨기고 얼굴을 정면과 양쪽 사선, 측면에서 대조해 줘.
눈꼬리와 턱을 고친 다음 헤어와 의상을 만들어 줘.
Blender 편집본과 방송용 GLB를 따로 검수해 줘. 실제 송출 시험은 내가 할게.
```

### 작업 이어가기와 손 수정

```text
$avatar-studio ./work/session.md를 읽고 마지막으로 채택한 버전에서 이어서 작업해 줘.
정면 눈매와 가르마는 그대로 두고 65도에서 볼이 꺼져 보이는 부분만 고쳐 줘.
양쪽 사선과 정면에서 수정 전후를 확인하고 작업 기록을 남겨 줘.
```

```text
$avatar-studio 양손을 리그 전 기본형과 힘을 빼고 내린 자세에서 먼저 봐 줘.
손바닥·손등·양옆과 사선에서 엄지 뿌리, 각 마디의 길이와 손가락 사이를 맞춰 줘.
소매를 켜고 쥐는 중간 자세와 GLB를 다시 연 결과도 비교해 줘.
```

시트만으로 먼저 만들고 기존 완성본과 비교하려면 그 조건을 알려 주세요. 기존 모델과 파생 자료를 격리하고 독립 제작본을 저장·고정한 뒤에 비교합니다.

### 준비할 환경

- 원화 검토와 모델링에는 Codex가 작업 파일을 읽고 Blender를 실행하고 렌더를 확인할 수 있어야 합니다. 도구는 Blender 4.5 LTS와 Python 3.10에서 확인했습니다.
- 기본 GLB 검사와 기준점 계산은 Python 표준 라이브러리로 동작합니다. PNG 윤곽에는 Pillow, 실시간 검수에는 Three.js, 웹 보조 움직임에는 JavaScript, 메시 축소에는 meshoptimizer를 사용합니다. 양식을 쓰는 데는 개발 패키지를 설치할 필요가 없습니다.
- 이 저장소에는 공개용 빈 양식과 가상의 소품 예시가 있습니다. 개인 원화와 제작 결과는 저장소 밖에 보관하세요. 캐릭터별 닮음과 실제 방송 앱 호환성은 따로 확인해야 합니다.

<a id="en"></a>

## Get started in English

### Install and make an avatar

Install Blender, then ask Codex to install the skill. The skill compares renders with your drawings from matching angles, helps refine the face, hair, hands, clothing and motion, and checks the rigged GLB for streaming.

```text
$skill-installer Install the skill at https://github.com/ListenJae/codex-avatar-studio/tree/main/skills/avatar-studio
```

Alternatively, copy the entire [avatar-studio](skills/avatar-studio) directory into your Codex skills folder, usually `~/.codex/skills`. The installed skill includes the [offline sheet editor](skills/avatar-studio/assets/sheets.html). Attach your finished art or give Codex its folder path.

```text
$avatar-studio Build a new full-body character from the references in ./sheets.
Hide the hair first. Review the face from the front, both three-quarter views and in profile.
Adjust the outer eye corners and chin before moving to the hair and outfit.
Check the editable Blender file and the streaming GLB separately. I will test the live setup.
```

### Continue a project or correct the hands

```text
$avatar-studio Read ./work/session.md and continue from the last accepted version.
Keep the front eye shape and hair part. Fix the hollow cheek visible at 65 degrees.
Compare the front and both oblique views before and after. Update the session notes.
```

```text
$avatar-studio Inspect both hands before rigging and in a relaxed pose.
Check the thumb base, joint lengths and finger webs from the palm, back, sides and oblique views.
Restore the sleeves, inspect a half-closed grip, then compare with the reloaded GLB.
```

For an independent build, ask Codex to work from the sheets alone and save a sealed copy before viewing the previous model or any images, code or measurements derived from it.

### What you need

- Codex needs access to the project files, Blender and the rendered images. The tools have been tested with Blender 4.5 LTS and Python 3.10.
- Basic GLB checks and landmark fitting use the Python standard library. Optional tools use Pillow for silhouettes, Three.js for real-time review, JavaScript for secondary motion and meshoptimizer for reduction. Using the sheet templates requires no developer packages.
- The repository includes blank sheets and a fictional prop example. Keep private artwork and project outputs outside the repository. Check likeness on your own character and test compatibility in your streaming app.

<a id="licenses"></a>

## 라이선스 · Licenses

© 2026 ListenJae

| 적용 대상 · Scope | 라이선스 · License |
| --- | --- |
| 스킬, Blender 스크립트, 개발 도구, 테스트 및 아래에 별도로 표시되지 않은 저장소 파일 · Skill, Blender scripts, developer tools, tests and other repository files unless listed below | [GPL-3.0-or-later](LICENSE) |
| 독립형 [시트 편집기](skills/avatar-studio/assets/sheets.html)의 코드 · Standalone sheet editor code | [MIT](skills/avatar-studio/LICENSES/MIT.txt) |
| 원화 시트 디자인 10종, 예시 그림, 미리보기, [양식 안내서](templates/README.md) 및 편집기·PDF·ZIP에 포함된 해당 자료 · Ten template designs, example artwork, preview and sheet guide, including their copies in the editor, PDF and ZIP | [CC BY 4.0](skills/avatar-studio/LICENSES/CC-BY-4.0.txt) |

**원화가와 모델러**는 유료 의뢰에도 양식을 사용할 수 있습니다. 양식이나 예시를 공유할 때는 출처와 [CC BY 4.0 링크](https://creativecommons.org/licenses/by/4.0/)를 표시하고 수정한 경우 변경 사실을 밝혀 주세요. [출처 표기 예시](templates/README.md#ko)를 참고하세요.

**Artists and modelers** can use the templates for paid commissions. When sharing a template or example, credit the creator, link to [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) and indicate any changes. See the [sample credit](templates/README.md#en).

**직접 만든 원화와 3D 모델**에는 도구를 사용했다는 이유만으로 위 라이선스가 적용되지 않습니다. 사용 권한을 보유한 작품은 방송, 수익화, 커미션, 모델 판매에 쓸 수 있습니다. 제3자 소재와 계약 조건은 별도로 확인하세요.

**Your original art and 3D models** do not inherit these licenses simply because you used the tools. You can stream, monetize, take commissions and sell models when you hold the necessary rights. Check third-party asset licenses and your agreements.

<a id="guides"></a>

## 도구 안내 · Guides

| 작업 · Task | 한국어 | English |
| --- | --- | --- |
| 제작 순서 · Workflow | [스킬 사용과 검수 기준](skills/avatar-studio/SKILL.md) | [Using the skill and reviewing the result](skills/avatar-studio/references/workflow.en.md) |
| 원화 · Sheets | [기준점과 윤곽 맞추기](skills/avatar-studio/references/sheets.md) | [Landmarks and silhouette overlays](skills/avatar-studio/references/sheets.en.md) |
| 조형 · Modeling | [두상·체형·의상·안감](skills/avatar-studio/references/modeling.md) | [Face, body, garments and lining](skills/avatar-studio/references/modeling.en.md) |
| 손 · Hands | [연결된 손과 6방향 검수](skills/avatar-studio/references/hands.md) | [Hand topology and six-view review](skills/avatar-studio/references/hands.en.md) |
| 표정 · Expressions | [눈 감기와 표정 혼합](skills/avatar-studio/references/expressions.md) | [Eyelids and expression mixing](skills/avatar-studio/references/expressions.en.md) |
| 헤어 · Hair | [헤어 커브와 GLB용 다발](skills/avatar-studio/references/groom.md) | [Hair curves and GLB locks](skills/avatar-studio/references/groom.en.md) |
| 리그 · Rig | [몸의 회전과 방송용 출력](skills/avatar-studio/references/studio.md) | [Distributed turns and studio handoff](skills/avatar-studio/references/studio.en.md) |
| 보조 움직임 · Secondary motion | [머리와 옷의 지연·복귀](skills/avatar-studio/references/secondary.md) | [Hair and cloth follow-through](skills/avatar-studio/references/secondary.en.md) |
| 비교 · Review | [고정 카메라·동작 영상·부위별 비교](skills/avatar-studio/references/review.md) | [Matched cameras, pose sweeps and videos](skills/avatar-studio/references/review.en.md) |
| GLB | [변형 표면·경량화·클립](skills/avatar-studio/references/exchange.md) | [Deformed surfaces, reduction and clips](skills/avatar-studio/references/exchange.en.md) |
| 기록 · Notes | [작업 기록 양식](skills/avatar-studio/assets/session.md) | [Session template](skills/avatar-studio/assets/session.en.md) |

[기준점 예제 · Landmark example](skills/avatar-studio/assets/landmarks.json) · [손 치수 예제 · Hand study](skills/avatar-studio/assets/hand-study.json) · [GLB 조건 예제 · GLB contract](skills/avatar-studio/assets/example-contract.json)

## 개발자 검사 · Developer checks

저장소 루트에서 실행합니다. 실제 캐릭터 자료는 필요하지 않습니다.

Run from the repository root. The tests use synthetic fixtures.

```sh
python -m unittest discover -s tests -v
node tests/spring-player.mjs
node tests/shape-mix.mjs
node tests/pose-clips.mjs
node tests/three_surface.mjs
node tests/mesh_budget.mjs
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tests/blender_suite.py
```

마지막 명령에 `-- --skill <설치한 스킬 경로>`를 붙여 설치본을 검사할 수 있습니다. 실제 메시 축소 검사는 `mesh_budget.mjs` 뒤에 로컬 meshoptimizer 모듈의 경로를 붙입니다. 이 검사는 도구의 동작을 확인합니다. 캐릭터의 완성도와 라이브 앱 시험은 별도입니다.

Append `-- --skill <path-to-installed-skill>` to the Blender command to test an installation. Pass a local meshoptimizer module path after `mesh_budget.mjs` to test actual reduction. These checks exercise the tools. Review the full character and live app separately.

### 양식을 바꾼 경우 · Rebuilding the templates

[원본 편집기](skills/avatar-studio/assets/sheets.html)와 [동봉 안내](templates/README.md)를 수정한 뒤 아래 명령을 실행합니다. Chrome·Chromium 또는 Edge와 한글 글꼴이 필요합니다. 브라우저 경로를 지정하려면 `CHROME_PATH`를 사용하세요.

After editing the [source editor](skills/avatar-studio/assets/sheets.html) or [included instructions](templates/README.md), run the commands below. Use Chrome, Chromium or Edge and a font with Hangul support. Set `CHROME_PATH` for a custom browser location.

```sh
npm ci --prefix tools/sheets --ignore-scripts
npm run build --prefix tools/sheets
npm test --prefix tools/sheets
```

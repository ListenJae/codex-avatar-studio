---
name: avatar-studio
license: GPL-3.0-or-later (editor code MIT, V2 sheet designs and example under Avatar Studio Template License 1.0)
description: "캐릭터 시트로 Blender 버튜버 아바타를 새로 만들거나 기존 작품을 다듬고, 얼굴·헤어·손·의상·리그를 실제 렌더로 비교하며 수정한다. 편집용 .blend와 방송용 GLB 제작, 품질 비교, 다각도 검수, 관통과 특정 부위 재작업에 사용한다. 한영 원화 시트 양식과 작성 예시를 제공한다. Use for bilingual character sheet templates, reference-guided Blender avatar modeling, visual iteration, hand and face review, and rigged GLB handoff."
---

# Avatar Studio

[한국어 작업 순서](#작업-경계와-기준) · [English workflow and tool guides](references/workflow.en.md)

## 원화 시트 V2 다운로드 · Download V2 character sheets

[PSD · PNG · SVG · HTML · PDF (ZIP)](https://raw.githubusercontent.com/ListenJae/codex-avatar-studio/main/templates/Avatar-Studio-Sheets-V2.zip) · [A3 PDF](https://raw.githubusercontent.com/ListenJae/codex-avatar-studio/main/templates/Avatar-Studio-Sheets-V2.pdf) · [오프라인 편집기 · Offline editor](assets/sheets.html)

시트 편집기는 Chrome 또는 Edge에서 별도 설치 없이 오프라인으로 쓸 수 있다. 3D 아바타 제작에는 Codex와 이 스킬, Blender가 필요하다.

The sheet editor runs offline in Chrome or Edge with no extra installation. Building a 3D avatar requires Codex, this skill and Blender.

양식만 요청하면 ZIP과 PDF 링크, 설치된 `assets/sheets.html` 파일의 위치를 안내한다. 필요한 경우 독립 실행되는 HTML을 작업 폴더에 복사한다. 얼굴 인상 01과 완성 실루엣 05부터 시작하고 손이 중요하면 09를 추가하도록 제안한다. 빈 양식과 작성 예시는 제작용 원화에서 제외한다. 편집기 작업 파일(JSON)은 보관용이며 완성한 장은 PNG로 전달하도록 안내한다. 이미 있는 그림은 그대로 쓸 수 있다.

Reply in the user's language. For a template request, share the ZIP, printable PDF and local `assets/sheets.html` path. Copy the self-contained editor into the project if helpful. Suggest 01 Facial identity and 05 Costume turnaround first, plus 09 Hands for close-ups. Existing drawings work too. Use finished PNGs for production. Keep project JSON files for editing and exclude blank sheets and the fictional example. Start modeling only when requested.

## 제작과 검수 · Modeling and review

사용자가 이번에 요청한 제작·수정·비교 범위를 먼저 파악한다. 형상을 직접 만들고, 렌더를 열어 닮지 않은 이유를 찾고, 원인이 해결될 때까지 고쳐서 다시 본다. 명백한 오류는 스스로 고친다. 원화와 맥락으로 결정하기 어렵고 결과를 크게 바꾸는 선택만 사용자에게 묻는다.

## 작업 경계와 기준

- 새 캐릭터는 빈 장면에서 시작한다. [시트 목록과 예시](references/sheets.md)를 보고 실제 파일을 연다. 얼굴 확대, 두상, 체형, 착장, 손, 표정, 소재·가동 시트를 역할별로 연결한다. 좌우 반전과 버전 차이를 기록한다. 같은 그림이 여러 역할을 할 수 있다.
- **시트만으로 독립 제작한 뒤 비교**하라는 요청이면 기존 모델과 그 렌더·제작 코드·파생 치수를 제작 중 참조하지 않는다. 허용된 시트끼리 비교한다. 새 결과를 저장하고 재검수한 뒤 [파일과 해시를 고정한다](references/review.md#독립-제작본과-수정본-나누기). 그다음 비교 대상을 따로 연다. 비교 후 바뀐 버전은 별도 실험으로 남긴다.
- **기존 작품 수정**이면 원본을 보존하고 직전 채택본에서 분기한다. **특정 작품 수준**이 목표라면 사용자가 허용한 시점부터 그 작품이 실제로 보여 주는 형상·재질·가동·출력 품질을 같은 조건에서 대조한다. 캐릭터 고유의 비율, 배색, 장식은 해당 시트에서 정한다.
- [작업 기록](assets/session.md)을 작업 폴더에 둔다. 이어서 할 때는 최신 채택본, 사용자가 기각한 결과와 이유, 고정한 특징, 미해결 결함과 연결된 그림부터 연다. 기각본은 새 수정의 채택 기준으로 승격하지 않는다.

## 전신을 새로 만들 때

1. 시트별로 같은 높이 두 곳을 잡고 앵글과 비율을 고정한다. [기준점과 윤곽의 대조](references/sheets.md)를 써서 큰 차이가 난 단면부터 수정한다. 옆·뒤가 다르면 모든 그림을 평균 내기 전에 자세와 가려진 부분부터 확인한다.
2. 눈과 입이 실제로 열리는 [두상](references/modeling.md#face), 목과 턱 밑, 편하게 내린 양손을 먼저 만든다. 색과 머리카락을 숨겨도 형태가 맞는지 보고, 시트에서 가장 어려운 표정이나 손동작까지 좁게 실험한다. 정면 하나로 채택하지 않는다.
3. 헤어의 덩어리와 끝, 몸체와 안쪽 옷, [두께가 있는 겉감과 안감](references/modeling.md#lining), 액세서리를 조립한다. 수정하기 쉬운 단위로 남긴다. 팔과 턱, 머리카락이 실제로 지나가는 공간을 확인한다.
4. [포즈 경로](references/review.md#sweep)에 좌우·중간·최대·복귀와 실제로 움직여야 하는 관절을 넣는다. 먼저 동작이 먹혔는지 확인한 뒤 교차와 접촉 결과를 읽는다. [뒤따르는 모발·천](references/secondary.md)은 방향이 바뀌는 순간부터 정지까지 순서대로 재생한다. 움직임을 대조할 때는 [같은 입력으로 두 리그를 재생](references/review.md#take)하고 방향 전환과 감속을 나란히 본다.
5. 다시 연 편집본과 목표 로더를 함께 확인한다. 손목·눈꺼풀·장식이 달라지면 [변형된 표면](references/exchange.md)까지 비교해서 원본, 전달 과정, 경량화 중 어느 단계에서 문제가 생겼는지 구분한다.

## 한 번 수정할 때마다

1. **관찰한다.** 표정, 포즈, 조명과 카메라 차이를 먼저 분리한다. 눈꼬리 기울기, 손가락 끝이 만드는 선, 앞머리 교차 순서처럼 같은 각도에서 다시 확인할 수 있는 특징을 짚는다. 관찰과 추정을 나눈다.
2. **원인을 좁힌다.** 가림을 끄고 무채색과 원래 재질, 전신 크기와 부위 확대를 본다. 중립부터 이상하면 바탕 형상과 단면으로 돌아간다. 움직일 때만 무너지면 축·가중치·보정 키를, 내보낸 뒤만 깨지면 변환과 로더를 확인한다.
3. **직접 고친다.** 작업 폴더에 캐릭터별 Blender 코드와 편집 가능한 형상을 남긴다. 아래 도구에는 시트에서 읽은 치수와 방향을 준다. 예제 데이터는 동작 확인용이다. 같은 오류가 남으면 표면을 덧대기 전에 단면·연결·부착 방식부터 다시 정한다.
4. **다시 본다.** [고정 카메라 도구](references/review.md)로 원화, 이전 채택본과 수정본의 PNG를 실제로 연다. 문제 각도·반대편·주변 부위·방송 크기에서 확인한다. 한 시점만 나아졌거나 고정한 특징이 깨졌으면 보류하고 이전 버전에서 수정 범위를 좁힌다.
5. **판단을 남긴다.** 무엇을 보고 무엇을 바꿨는지, 남은 차이와 근거 그림을 기록한다. 사용자가 지적한 결함은 같은 시점의 재확인 결과를 남길 때까지 열린 상태로 둔다. 여러 판을 대조할 때는 [부위별 비교 화면](references/review.md#여러-부위와-버전을-한-화면에서-보기)에 원본과 수정본을 모두 남긴다. 판단에 도움이 되는 비교 이미지를 공유한다. 사용자가 중간 확인을 요청하면 그 지점에서 멈춘다.

## 부위별 제작과 보류 조건

요청 범위에 해당하는 행의 문서를 먼저 읽는다. 보이는 결함이 남은 부위는 임시 상태로 표시하고 원인을 수정한다. 다른 독립 작업은 이어갈 수 있다.

| 부위와 도구 | 실제로 열어 볼 그림 | 이 상태에서는 채택 보류 |
| --- | --- | --- |
| [두상과 얼굴](references/modeling.md#face) | 가림 없는 정면·양쪽 45°·65°·옆면과 원래 재질 | 볼 꺼짐, 턱·입 돌출 오류, 옆에서 휘는 눈, 조명을 끄면 무너지는 인상 |
| [표정과 눈꺼풀](references/expressions.md) | 중립·감기 중간·직전·완전 닫힘·눈웃음·시선과 발화 조합 | 흰자·하이라이트 누출, 아이라인 분리, 입술의 틈, 겹쳐 적용된 보정 |
| [헤어와 장식](references/groom.md) | 큰 흐름만, 결 포함, 위·뒤 사선, 정지와 회전 | 노출된 받침, 의도하지 않은 덩어리 광택, 뜬 뿌리, 안경·귀·깃 관통 |
| [손](references/hands.md) | 리그 전 양손을 분리해 손바닥·손등·양쪽 옆·사선, 이후 소매를 켠 채 편하게 내린 자세와 제스처 | 기본형부터 갈고리 같은 손끝, 붙은 손가락, 얇은 엄지 뿌리, 뜬 손톱, 접촉 오류 |
| [체형과 옷](references/modeling.md#outfit) | 겉옷 전후·팔 올림·소맷속·안감과 발 접지 | 기본 몸체나 안쪽 옷의 구멍, 팔뚝 노출 오류, 겹친 천의 관통, 떠 있는 부속 |
| [목·어깨와 출력](references/studio.md) / [경량화](references/exchange.md) | 복합 회전과 복귀, 편집본 재열기, GLB 재가져오기 | 회전 누적, 굳은 어깨, 고개와 같이 끌리는 옷, 빠진 스킨·모프·머릿결, 축소 뒤 생기는 [검은 점과 구멍](references/exchange.md#줄인-뒤에만-생기는-검은-점과-구멍) |

## 전달

요청한 편집본·방송용 파일, 조작법, 실제 비교 그림과 미해결 항목을 제공한다. 스크립트 실행, 메시 검사, 스킨·모프 이름만으로 시각적 동등성을 선언하지 않는다. 부위 예제, 캐릭터 통합 검수, 실제 앱 시험은 확인한 범위대로 구분한다. 사용자가 최종 시험을 따로 진행하면 카메라·마이크·송출을 켜지 않는다. 원화와 모델은 요청된 범위 안에서만 다룬다.

## 라이선스 · Licenses

© 2026 ListenJae · [Avatar Studio](https://github.com/ListenJae/codex-avatar-studio)

- 스킬과 스크립트 기본 라이선스 · Default for the skill and scripts — [GPL-3.0-or-later](LICENSES/GPL-3.0-or-later.txt)
- `assets/sheets.html` 편집기 코드 · Editor code — [MIT](LICENSES/MIT.txt)
- V2 원화 양식과 예시 · V2 designs and example — [Avatar Studio Template License 1.0](LICENSES/Avatar-Studio-Template-1.0.txt)
- [V1 양식과 예시 · V1 kit](https://raw.githubusercontent.com/ListenJae/codex-avatar-studio/main/templates/Avatar-Studio-Sheets.zip) — [CC BY 4.0](LICENSES/CC-BY-4.0.txt)

V2는 상업 작업과 고객별 납품을 허용합니다. 양식 자체는 수정본도 유료 배포할 수 없습니다. 무료 공유와 납품 시 양식 출처와 변경 사항을 표시하세요.

V2 permits commercial work and custom client delivery. Do not sell original or modified templates themselves. Credit the templates and indicate changes when sharing or delivering them.

# Avatar Studio for Codex

캐릭터 시트를 보고 Blender 아바타를 제작하고 다듬는 **Codex 스킬**입니다. Codex가 시트의 기준을 정하고, 직접 모델링하고, 같은 시점으로 다시 렌더해서 차이가 남은 부위를 고칩니다. 사용자가 좋다고 한 특징과 시도했지만 채택하지 않은 수정도 기록합니다.

An iterative Blender avatar workflow for Codex. Build from character sheets, compare fixed-camera renders, preserve approved features and check the exported GLB against the intended viewer. The working guides are in Korean.

## 설치와 첫 작업

Codex에서 다음과 같이 요청합니다.

```text
$skill-installer https://github.com/ListenJae/codex-avatar-studio/tree/main/skills/avatar-studio 에 있는 스킬을 설치해 줘.
```

또는 [avatar-studio](skills/avatar-studio) 폴더 전체를 개인 Codex 스킬 폴더에 복사합니다. 기본 위치는 `~/.codex/skills/avatar-studio`입니다. 다음 요청에 시트 폴더나 첨부 이미지를 지정합니다.

```text
$avatar-studio ./sheets의 시트를 읽고 새 캐릭터를 만들어 줘.
얼굴부터 시작해서 머리카락을 숨긴 상태로 정면과 양쪽 사선, 측면을 비교해 줘.
눈꼬리와 턱이 다른 부분을 고친 다음 헤어와 의상으로 넘어가.
편집용 .blend와 방송용 .glb를 따로 만들어 줘. 실제 송출 시험은 내가 할게.
```

이미 확정한 작업을 이어갈 때는 작업 기록과 편집본의 위치를 알려 줍니다.

```text
$avatar-studio ./work/session.md를 읽고 마지막으로 채택한 버전에서 이어서 작업해 줘.
정면 눈매와 가르마는 그대로 두고 65도에서 볼이 꺼져 보이는 부분만 고쳐 줘.
양쪽 사선과 정면에서 수정 전후를 확인하고 다음 작업 기록을 남겨 줘.
```

손의 모양이 어색하다면 해당 부위만 떼어 작업할 수 있습니다.

```text
$avatar-studio 양손을 리그 전 기본형과 힘을 빼고 내린 자세에서 먼저 봐 줘.
손바닥·손등·양옆과 사선에서 엄지 뿌리, 각 마디의 길이와 손가락 사이를 맞춰 줘.
소매를 켜고 쥐는 중간 자세와 GLB를 다시 연 결과도 비교해 줘.
```

시트만으로 독립 제작한 결과를 기존 완성본과 비교하려면 그 조건을 밝혀 주세요. 제작 중에는 기존 완성본과 파생 자료를 분리하고, 결과 파일을 고정한 뒤에 대조합니다.

## 무엇을 준비하나요?

- [시트 목록과 배치 예시](skills/avatar-studio/references/sheets.md)에 얼굴, 두상, 헤어, 체형, 완성 의상, 분리 의상, 표정, 장식, 손, 가동과 소재의 예가 있습니다. 한 장에 여러 항목이 있어도 됩니다. 가려진 부분은 추정으로 기록합니다.
- 실제 제작에는 Codex가 파일을 읽고 Blender를 실행하고 결과 이미지를 확인할 수 있는 환경이 필요합니다. 도구는 Blender 4.5 LTS와 Python 3.10에서 확인했습니다. 기본 GLB 검사와 기준점 계산은 Python 표준 라이브러리로 동작합니다. PNG 실루엣을 읽을 때는 Pillow가 필요합니다. 선택 도구인 실시간 검수, 보조 움직임, 메시 축소에는 각각 Three.js, JavaScript 실행 환경, meshoptimizer를 씁니다.
- 이 저장소에는 캐릭터 원화, 모델과 학습 가중치가 없습니다. 특정 수준의 닮음이나 방송 앱 호환성을 자동으로 보장하지 않습니다. 작업 이미지와 산출물은 별도 작업 폴더에 보관하세요.

## 작업 도구

| 목적 | 사용법 |
| --- | --- |
| 시트 대조 | [다각도 기준점과 투명 PNG 단면 측정](skills/avatar-studio/references/sheets.md) · [원화 위에서 차이 확인](skills/avatar-studio/references/sheets.md#원화에-렌더와-측정점을-겹쳐-보기) · [측정값 예시](skills/avatar-studio/assets/landmarks.json) |
| 얼굴과 옷 | [목까지 이어지는 얼굴과 표정](skills/avatar-studio/references/modeling.md#face) · [겉감·안감·가장자리와 UV 주름](skills/avatar-studio/references/modeling.md#lining) |
| 모델링 | [측정한 단면·헤어 경로·옷감·셀 채색](skills/avatar-studio/references/modeling.md#outfit) |
| 손 | [손바닥·엄지·손톱이 연결된 메시, 관절 시험, 손목 기준 6방향 검수](skills/avatar-studio/references/hands.md) · [연습용 치수](skills/avatar-studio/assets/hand-study.json) |
| 표정 | [눈 감기·눈웃음의 닫힘선, 단일 모프 출력, 발화와 표정의 혼합](skills/avatar-studio/references/expressions.md) |
| 머릿결 | [하나의 경로에서 편집용 Hair Curves와 텍스처를 넣은 GLB용 메시 만들기](skills/avatar-studio/references/groom.md) |
| 몸의 회전 | [척추·목·머리에 회전을 분배하고 쇄골과 의상 확인](skills/avatar-studio/references/studio.md) |
| 동작 영상 | [서로 다른 리그에 같은 입력을 주고 1프레임부터 재생해 비교 MP4 만들기](skills/avatar-studio/references/review.md#take) · [표준 GLB 재생 예제 만들기](skills/avatar-studio/references/exchange.md#clips) |
| 보조 움직임 | [Blender와 웹의 지연·정지·복귀](skills/avatar-studio/references/secondary.md) |
| 포즈 검사 | [좌우 경로, 손끝의 접점, 움직이지 않은 관절과 머리카락 관통](skills/avatar-studio/references/review.md#sweep) |
| 시각 검수 | [정투영 렌더, 원화와 수정 전후 겹쳐 보기, 포즈 연속 렌더와 여러 판 비교](skills/avatar-studio/references/review.md) |
| 방송용 GLB | [관절, 모프 이름, 스킨 속성과 내부 리소스 점검](skills/avatar-studio/references/studio.md) |
| 내보낸 결과 | [경량화, 실제 변형 표면의 대조와 관절 가중치 보정](skills/avatar-studio/references/exchange.md) |
| 다음 대화 | [채택본과 남은 문제를 적는 양식](skills/avatar-studio/assets/session.md) |

비교 화면은 로컬 HTML에서 동작합니다. 각도별로 원화와 이전 렌더를 전환하고, 겹침 비율과 눈금을 조절하고, 같은 위치를 함께 확대할 수 있습니다. 실제 방송 앱의 동작은 앱에서 별도로 확인합니다.

## 도구 자체 검사

저장소 루트에서 실행합니다. 예제 모델이나 원화가 필요하지 않습니다.

```sh
python -m unittest discover -s tests -v
node tests/spring-player.mjs
node tests/shape-mix.mjs
node tests/pose-clips.mjs
node tests/three_surface.mjs
node tests/mesh_budget.mjs
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tests/blender_suite.py
```

Blender 검사는 임시 폴더에서 가상 치수로 형상을 만들고, 얼굴과 목, 안감 UV, 양손의 쥐기와 회전, 감김 경로, 헤어 결, 지연 동작, 저장본 재열기와 GLB 왕복을 확인합니다. 설치본 검사에는 마지막 명령 뒤에 `-- --skill <설치한 avatar-studio 폴더>`를 붙입니다. JS 검사는 외부 패키지 없이 실행되며 실제 축소 연산은 마지막 Node 명령 뒤에 로컬 meshoptimizer 모듈의 경로를 붙이면 추가로 검사합니다. 개별 부위 검사는 캐릭터 전체의 품질 평가와 별개입니다.

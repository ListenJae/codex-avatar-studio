# Avatar Studio V2 · 캐릭터 원화 시트 / Character sheets

[**V2 양식 10종 ZIP · Download V2**](https://raw.githubusercontent.com/ListenJae/codex-avatar-studio/main/templates/Avatar-Studio-Sheets-V2.zip) · [A3 인쇄본 · Printable PDF](https://raw.githubusercontent.com/ListenJae/codex-avatar-studio/main/templates/Avatar-Studio-Sheets-V2.pdf) · [사용 조건 전문 · Full license](https://github.com/ListenJae/codex-avatar-studio/blob/main/skills/avatar-studio/LICENSES/Avatar-Studio-Template-1.0.txt)

[한국어](#ko) · [English](#en) · [시트별 활용법 · Sheet index](#index) · [V1](#v1)

<a id="ko"></a>

## 한국어

**시트 편집은 별도 설치 없이 가능합니다.** ZIP 전체를 풀고 Chrome 또는 Edge에서 `sheets.html`을 여세요. 인터넷 연결 없이 작업할 수 있습니다. **3D 아바타를 제작하려면 Codex와 Avatar Studio 스킬, Blender가 필요합니다.**

### 처음 한 장 만들기

1. **작성 예시**를 눌러 08번 소품 설계도를 살펴보세요. 카세트 플레이어가 벨트에 달리는 방향, 클립의 회전각과 외장 재질이 따로 표시됩니다. **돌아가기**를 누르면 내 작업이 다시 열립니다.
2. 전신 작업은 **01 얼굴 인상**과 **05 완성 실루엣**부터 시작하세요. 캐릭터와 버전은 모든 장에 공통입니다. L과 R은 캐릭터의 좌우입니다. 04와 05는 같은 크기와 위치에 맞춰 겹쳐 볼 수 있습니다.
3. 칸에 PNG·JPEG·WebP를 놓거나 칸을 클릭해 불러옵니다. 좁은 화면에서는 목록에서 칸을 고르고 **추가**를 누르세요. 그림을 드래그하거나 방향키로 옮기고 크기를 맞춥니다. Shift를 누르고 방향키를 쓰면 더 크게 움직입니다. **기준선**을 꺼도 됩니다. 메모와 색상 여섯 칸은 장별로 저장됩니다.
4. **PNG 저장**으로 완성한 한 장을 내보내세요. 손은 09에서 왼손과 오른손을 선택할 수 있습니다. 반대편 그림으로 교체하기 전에 먼저 작업한 손의 PNG와 작업 파일을 저장하세요.
5. **작업 저장**은 10장과 원본 이미지를 `Avatar-Studio-Project-V2.json`에 모읍니다. **작업 열기**로 이어 작업하세요. 자동 저장이나 서버 전송은 없습니다. JSON과 SVG는 잘려서 안 보이는 원본 영역도 포함합니다. 보이는 부분만 공유할 때는 PNG를 쓰세요.

### 그림 앱에서 작업하기

| 파일 | 용도 |
| --- | --- |
| PSD | 300 ppi의 바탕, 기준선, 원화, 항목, 메모 5개 레이어가 있습니다. 원화 레이어에 그리세요. 문자는 이미지입니다. |
| PNG | 4960 × 3508 px 투명 틀을 원화 위에 얹습니다. 기준선을 끄고 **빈 투명 틀**로 저장할 수도 있습니다. |
| SVG | 벡터 편집기로 항목명과 선을 고칩니다. 한글이 빠지면 한글 지원 글꼴을 지정하세요. |
| PDF | A3 가로 10장입니다. A4로 인쇄할 때는 비율을 유지하세요. |
| example | 카세트 플레이어 예시를 PNG와 SVG로 볼 수 있습니다. |

[스킬 설치](https://github.com/ListenJae/codex-avatar-studio#ko) 후 완성한 그림만 별도 폴더에 모아 요청하세요. 기존 원화도 사용할 수 있습니다.

```text
$avatar-studio ./sheets에서 얼굴과 의상 원화를 확인해 전신 아바타를 만들어 줘.
추정한 부분을 알려 주고 손과 소품이 만나는 지점을 확인해 줘.
Blender 편집본과 방송용 GLB를 각각 검수해 줘.
```

### 이용 조건 요약

상업적 이용, 유료 커미션, 고객별 편집본 납품과 완성 모델 판매가 가능합니다. **양식이나 예시 자체는 수정본을 포함해 유료로 제공할 수 없습니다.** 유료 묶음, 구독 전용 파일, 구매자 전용 부록도 포함됩니다. 출처를 표시하면 무료 공유가 가능합니다. 양식이나 예시가 포함된 파일을 공유하거나 납품할 때는 아래처럼 표시하고 실제 변경 내용을 적으세요. 양식과 예시가 들어 있지 않은 독립 작품에는 이 약관에 따른 표시가 필요 없습니다.

> [Avatar Studio V2](https://github.com/ListenJae/codex-avatar-studio) © 2026 ListenJae · [Avatar Studio Template License 1.0](https://github.com/ListenJae/codex-avatar-studio/blob/main/skills/avatar-studio/LICENSES/Avatar-Studio-Template-1.0.txt) · 원화와 치수 추가

ZIP의 `LICENSES/Avatar-Studio-Template-1.0.txt`와 편집기 하단 **사용 조건**에서 전문을 확인하세요. 편집기 코드와 이 사용 안내서는 MIT입니다. 재배포 시 `LICENSES/MIT.txt`의 저작권과 허가 고지를 포함하세요.

<a id="en"></a>

## English

**The sheet editor needs no extra installation.** Extract the entire ZIP, then open `sheets.html` in Chrome or Edge. It works offline. **Building a 3D avatar requires Codex, the Avatar Studio skill and Blender.**

### Make your first sheet

1. Open **Example** on sheet 08. The cassette player has separate views for belt placement, clip travel and surface finishes. Select **Back** to return to your work.
2. Start a full character with **01 Facial identity** and **05 Costume turnaround**. Name and version apply across all sheets. L and R refer to the character’s own sides. Draw 04 and 05 at the same scale to compare them as overlays.
3. Click a panel or drop in a PNG, JPEG or WebP. On a narrow screen, choose a panel from the list and select **Add**. Drag or use arrow keys to position images, hold Shift for larger steps and adjust the size slider. **Guides** are optional. Each sheet has a note and six swatches.
4. Choose **Save PNG** to export the current page. On 09, select left or right. Save the PNG and project before replacing one hand with the other.
5. **Save project** stores all ten sheets and original images in `Avatar-Studio-Project-V2.json`. Resume with **Open project**. The editor does not autosave or upload files. JSON and SVG include the original images beyond the crop. Share a PNG to show only what is visible.

### Work in a drawing app

| Format | How to use it |
| --- | --- |
| PSD | Draw on Artwork. Each 300 ppi document has five layers for paper, guides, artwork, labels and notes. Labels are rasterized. |
| PNG | Place the transparent 4960 × 3508 px frame above your work. For a clean copy, turn off guides and choose **Blank overlay PNG**. |
| SVG | Edit lines and labels in a vector editor. If Korean glyphs are missing, choose a font that supports Hangul. |
| PDF | Print the ten landscape A3 pages at actual size or scale proportionally for A4. |
| example | Inspect the cassette player study as PNG or SVG. |

[Install the skill](https://github.com/ListenJae/codex-avatar-studio#en), then put only finished art in a separate folder. Existing artwork also works.

```text
$avatar-studio Build a full avatar from the face and costume references in ./sheets.
Flag assumptions and check where the hands touch the prop.
Review the Blender master and streaming GLB separately.
```

### License summary

Commercial work, paid commissions, editable client deliverables and sales of finished models are allowed. **You may not sell the templates or sample artwork themselves, including modified versions.** This includes paid packs, subscriber downloads and purchase-only bonuses. Free sharing is permitted with credit. When sharing or delivering materials containing the templates or sample, use a credit like the one below and describe any changes. Separate creations containing neither the templates nor the sample need no credit under these terms.

> [Avatar Studio V2](https://github.com/ListenJae/codex-avatar-studio) © 2026 ListenJae · [Avatar Studio Template License 1.0](https://github.com/ListenJae/codex-avatar-studio/blob/main/skills/avatar-studio/LICENSES/Avatar-Studio-Template-1.0.txt) · Added artwork and dimensions

Read the full terms in `LICENSES/Avatar-Studio-Template-1.0.txt` or under **Licenses** in the editor. The editor code and this user guide use the MIT License. Retain the copyright and permission notices in `LICENSES/MIT.txt` when redistributing them.

<a id="index"></a>

## 시트별 활용법 · Sheet index

| 파일 · File | 한국어 | English |
| --- | --- | --- |
| `01_face` | 얼굴 인상 · 양쪽 볼과 비대칭 비교 | Facial identity · Compare cheeks and asymmetry |
| `02_head` | 두상과 목선 · 좌우 윤곽과 턱 아래 | Head and neck · Profiles and underside |
| `03_hair` | 헤어 흐름 · 모근부터 끝까지 | Hair construction · Roots, crossings and tips |
| `04_base` | 체형과 관절 · 네 방향과 관절 확대 | Body alignment · Four views and joint details |
| `05_outfit` | 완성 실루엣 · 04와 겹쳐 보기 | Costume turnaround · Overlay on 04 |
| `06_layers` | 의상 구조 · 겹침과 여밈 | Garment assembly · Layers and closures |
| `07_face_parts` | 표정과 발음 · 눈과 입 변화 | Expression keys · Blink and lip shapes |
| `08_props` | 소품 설계 · 크기와 부착 구조 | Prop engineering · Dimensions and mounts |
| `09_hands` | 손 구조와 동작 · 엄지와 접촉면 | Hand articulation · Thumb and grip |
| `10_motion` | 동작과 재질 · 자세와 표면 변화 | Motion and finish · Poses and surface response |

<a id="v1"></a>

## 이전 버전 · Previous edition

[V1 ZIP](https://raw.githubusercontent.com/ListenJae/codex-avatar-studio/main/templates/Avatar-Studio-Sheets.zip) · [V1 PDF](https://raw.githubusercontent.com/ListenJae/codex-avatar-studio/main/templates/Avatar-Studio-Sheets.pdf) · [V1 사용법 · Instructions](https://github.com/ListenJae/codex-avatar-studio/blob/144ebc11e26355c4a18b3b267fab99bd26d914ed/templates/README.md)

V1 작업 파일은 위 ZIP의 V1 편집기로 여세요. 배치가 달라 V2에서는 기존 작업 파일을 불러오지 않습니다. 새 시트에는 원본 그림을 다시 배치하세요. V1 양식과 예시는 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)을 유지합니다. 가능하면 재판매 대신 무료 다운로드 링크를 공유해 주세요.

Open V1 projects in the V1 editor from the ZIP above. V2 uses different layouts and will not open V1 project files. Place the original images in the new panels. V1 templates and examples retain [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We encourage sharing the free download link instead of reselling V1.

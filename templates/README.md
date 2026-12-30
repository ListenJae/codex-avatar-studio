# 원화 시트 · Character sheets

[**양식 10종 받기 · Download the complete ZIP**](https://raw.githubusercontent.com/ListenJae/codex-avatar-studio/main/templates/Avatar-Studio-Sheets.zip) · [A3 PDF](https://raw.githubusercontent.com/ListenJae/codex-avatar-studio/main/templates/Avatar-Studio-Sheets.pdf)

[한국어](#ko) · [English](#en) · [전체 목록 · Sheet index](#index)

<a id="ko"></a>

## 한국어

**시트 편집**은 ZIP을 푼 뒤 Chrome 또는 Edge에서 별도 설치 없이 오프라인으로 할 수 있습니다. Codex와 Blender는 필요 없습니다. **3D 아바타 제작**에는 Codex와 Avatar Studio 스킬, Blender가 필요합니다.

필요한 시트만 사용하세요. 전신이라면 **01 얼굴**과 **05 완성 착장**부터 시작하면 좋습니다. 손을 자주 보여 준다면 **09 손과 제스처**도 준비하세요. 이미 있는 원화를 양식에 맞춰 다시 그릴 필요는 없습니다.

1. ZIP을 모두 풉니다. **`sheets.html`** 을 Chrome 또는 Edge에서 열고 **작성 예시**로 장식 시트의 배치와 치수 표기를 봅니다. 예시는 가상의 핀입니다.
2. **돌아가기**를 누른 뒤 시트를 고릅니다. 캐릭터 이름과 버전은 모든 장에 적용됩니다. 칸을 누르거나 PNG·JPEG·WebP를 끌어 넣습니다. 좁은 화면에서는 칸 이름을 선택하고 **추가**를 누릅니다. 그림을 선택한 뒤 크기와 위치를 조정하세요. 방향키로 조금씩, Shift와 방향키로 더 크게 옮깁니다. 색 견본과 메모도 입력할 수 있습니다.
3. 작업한 장마다 **PNG 저장**을 눌러 원화 폴더에 저장합니다. **빈 투명 틀**은 메모와 원화를 제외한 투명 PNG를 받는 버튼입니다. **SVG 저장**은 보이는 부분 밖의 원본 그림도 포함하므로 공유 전에 확인하세요.
4. 나중에 이어서 작업하려면 **작업 저장**을 누릅니다. 모든 장의 원본 그림, 배치, 색과 메모가 `Avatar-Studio-Project.json` 하나에 담깁니다. 다시 `sheets.html`을 열고 **작업 열기**에서 이 파일을 선택하세요. 양손 그림이 다르면 손을 바꾸기 전에 현재 장의 PNG와 작업 파일을 저장합니다.
5. 브라우저는 원화를 서버에 보내거나 자동 저장하지 않습니다. 닫거나 새로 고치기 전에 다운로드한 파일을 확인하세요. 작업 파일과 SVG는 잘린 영역도 포함합니다. 보이는 부분만 공유할 때는 완성 PNG를 사용하세요.

| 폴더 또는 파일 | 사용법 |
| --- | --- |
| `PSD/` | 바탕, 기준선, 원화, 항목, 메모가 분리된 300ppi 파일입니다. **원화** 레이어를 선택합니다. 항목 글자는 이미지이며 글자를 바꾸려면 SVG를 사용하세요. |
| `PNG/` | 4960 × 3508px 투명 틀을 그림 위 레이어에 둡니다. 기준선 없는 틀은 브라우저에서 기준선을 끄고 저장합니다. |
| `SVG/` | 벡터 편집기에서 글자와 선을 편집합니다. 한글 글꼴이 필요한 경우 Noto Sans KR 등 한글을 지원하는 글꼴을 선택하세요. |
| `Avatar-Studio-Sheets.pdf` | A3 가로 10쪽입니다. A4 용지에는 비율을 유지해 맞춰 인쇄합니다. |
| `example/` | 장식의 위치·두께·고정부·움직임·재질을 함께 표시한 08번 예시입니다. |

**좌우는 캐릭터 기준입니다.** 반전하지 않은 정면 그림에서 캐릭터의 왼쪽 L은 화면 오른쪽입니다. 기본복과 완성 착장은 배율과 위·아래 기준을 맞춥니다. 점선은 배치를 돕는 예시이며 캐릭터의 비율을 정하지 않습니다. 좌우 손이 다르면 09에서 손을 선택하고 각각 별도 파일로 저장합니다.

3D 제작을 시작하려면 [스킬 설치 안내](https://github.com/ListenJae/codex-avatar-studio#ko)를 확인하세요. 완성한 그림만 별도 폴더에 모아 Codex에 첨부하거나 다음처럼 요청하세요. 예시 그림과 빈 시트는 제외합니다.

```text
$avatar-studio ./sheets에 넣은 원화를 읽고 새 전신 아바타를 만들어 줘.
시트마다 기준으로 삼은 부위와 추정한 부분을 기록해 줘.
손의 기본형과 움직임을 검수하고 Blender 편집본과 방송용 GLB를 따로 확인해 줘.
```

### 양식 사용과 출처 표기

- 양식 10종과 가상의 핀 예시, 이 안내서는 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)입니다. 유료 의뢰에도 사용할 수 있습니다. 양식이 보이는 작업물을 공유할 때는 출처와 라이선스 링크를 유지하고, 변경했다면 기존 변경 내역과 함께 수정 사실을 표시하세요. 출처를 게시물 설명에 적어도 됩니다.
- `sheets.html`의 편집기 코드는 MIT입니다. 코드를 재배포할 때는 저작권과 허가 고지를 포함하세요. ZIP의 `LICENSES/` 폴더에 두 라이선스 전문이 있습니다.
- 직접 추가한 원화와 별도로 만든 3D 모델에는 양식의 라이선스가 자동으로 적용되지 않습니다. 타인의 소재를 쓴 경우 이용 조건과 계약을 확인하세요.

출처 표기 예시 (작업에 맞게 수정)

> [Avatar Studio Character Sheets](https://github.com/ListenJae/codex-avatar-studio) © 2026 ListenJae · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · 원화 및 설명 추가

<a id="en"></a>

## English

**Edit sheets** offline in Chrome or Edge after extracting the ZIP. No extra installation is needed. You can edit without Codex or Blender. **Building a 3D avatar** requires Codex, the Avatar Studio skill and Blender.

Use the sheets you need. For a full avatar, start with **01 Face** and **05 Outfit turnaround**. Add **09 Hands and gestures** for close-ups. Existing reference art works as it is.

1. Extract the ZIP. Open **`sheets.html`** in Chrome or Edge. Choose **Example** to see how a fictional pin is drawn, measured and attached.
2. Choose **Back**, then pick a sheet. Character and version apply across sheets. Select a panel or drop a PNG, JPEG or WebP onto it. On narrow screens, select a panel by name and choose **Add**. Select an image to resize it. Drag or use the arrow keys to move it. Hold Shift for larger steps. Add swatches and a note for the sheet.
3. Choose **Save PNG** for each finished page. **Blank overlay PNG** exports just the transparent template. **Save SVG** embeds your complete source images, including areas outside the visible crop. Review these before sharing.
4. To continue later, choose **Save project**. All sheets, source images, placements, swatches and notes go into `Avatar-Studio-Project.json`. Reopen `sheets.html` and choose **Open project** to restore it. For different left and right hands, save the current PNG and project before replacing the drawings.
5. The editor runs locally. It does not upload or autosave your drawings. Check your downloads before closing or refreshing. Project files and SVGs include the areas outside the crop. Share a finished PNG to show only the visible area.

| Folder or file | How to use it |
| --- | --- |
| `PSD/` | Each 300 ppi file separates paper, guides, artwork, labels and notes. Select **Artwork** to draw. Text is rasterized. Use the SVG to change labels. |
| `PNG/` | Put the 4960 × 3508 px transparent overlay on a layer above your art. For a clean frame, turn off Guides in the browser and save a blank overlay. |
| `SVG/` | Change labels and lines in a vector editor. If Korean glyphs are missing, select a font with Hangul support such as Noto Sans KR. |
| `Avatar-Studio-Sheets.pdf` | Ten landscape A3 pages. Scale proportionally to print on A4 paper. |
| `example/` | Sheet 08 shows the placement, thickness, fastener, motion and materials of an accessory. |

**Use the character’s own sides.** In an unmirrored front view, the character’s left (L) appears on the viewer’s right. Use the same scale and top and bottom anchors for the base and outfit. The dashed guides are optional alignment aids. If the hands differ, select a side on 09 and save a separate file for each.

To start modeling, [install the skill](https://github.com/ListenJae/codex-avatar-studio#en). Put only your finished art in a separate folder. Leave out blank templates and the example. Attach your artwork to Codex or try the following request.

```text
$avatar-studio Build a new full-body avatar from the references in ./sheets.
Record which sheet guided each part and where you made assumptions.
Review the hands at rest and in motion. Check the editable Blender file and the streaming GLB separately.
```

### Using and crediting the sheets

- The ten templates, fictional pin example and this guide are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), including for paid commissions. When sharing a sheet, keep the credit and license link, indicate any changes and retain previous modification notices. You can put the credit in the post description.
- The editor code in `sheets.html` uses the MIT License. Include the copyright and permission notices when redistributing the code. The ZIP includes both license texts in `LICENSES/`.
- The template license does not automatically cover your own art or separately created 3D models. Check the terms of third-party assets and any agreements that apply.

Sample credit (adjust the changes to match your work)

> [Avatar Studio Character Sheets](https://github.com/ListenJae/codex-avatar-studio) © 2026 ListenJae · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · Added artwork and notes

<a id="index"></a>

## 시트 목록 · Sheet index

| 번호 · No. | 파일 · File | 한국어 | English |
| --- | --- | --- | --- |
| 01 | `01_face` | 얼굴과 비대칭 | Face and asymmetry |
| 02 | `02_head` | 가림 없는 두상 | Head without hair or accessories |
| 03 | `03_hair` | 헤어와 가르마 | Hair and parting |
| 04 | `04_base` | 체형과 기본복 | Body and base outfit |
| 05 | `05_outfit` | 완성 착장과 신발 | Outfit turnaround and footwear |
| 06 | `06_layers` | 의상 분해와 봉제 | Garment layers and construction |
| 07 | `07_face_parts` | 홍채, 눈 감기, 모음 | Irises, blink and visemes |
| 08 | `08_props` | 장식과 소품 | Accessories and props |
| 09 | `09_hands` | 손과 제스처 | Hands and gestures |
| 10 | `10_motion` | 가동과 소재 | Motion and materials |

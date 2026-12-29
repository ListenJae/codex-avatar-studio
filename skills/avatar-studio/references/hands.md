# 손의 형상부터 확정하기

## 조형과 원인 분리

**힘을 빼고 내린 손이 첫 기준이다.** 펼치거나 쥘 수 있어도 기본형이 이상하면 조형으로 돌아간다. 작업 중인 손과 원화의 손을 따로 확대하고, 손목과 중지 뿌리를 정렬한다. 화면에서 짧아 보이는 손가락은 옆에서 실제 길이와 굽힘을 나눠 본다.

| 관찰 | 먼저 볼 곳 | 수정과 재확인 |
| --- | --- | --- |
| 집게발처럼 말린다 | 리그와 표정 키를 끈 상태, 엄지 쪽과 새끼 쪽 옆면 | 마디 길이를 먼저 맞추고 관절별 휨을 푼다. 약지·새끼 끝이 손바닥을 향해 갑자기 꺾이는지 본다. |
| 장갑처럼 하나로 붙거나 포크처럼 벌어진다 | 손등에서 뿌리 아치, 손바닥에서 손가락 사이 골 | 각 뿌리의 높이와 첫 마디 방향을 따로 정한다. 물갈퀴가 너무 길면 골을 낮추고, 벌렸을 때 구멍이 생기면 연결부터 고친다. |
| 엄지가 옆에 붙인 막대처럼 보인다 | 손목 안쪽 살집부터 엄지 첫 관절까지 이어지는 사선, 엄지와 검지 사이 깊이 | 손바닥의 넓은 면에서 엄지 뿌리가 나오게 한다. 손톱이 다른 네 손가락과 같은 방향을 향하지 않게 엄지 축을 따로 잡는다. |
| 뿌리에서 갑자기 좁아지거나 끝이 뭉툭하다 | 마디별 가로·세로 단면, 손끝 지문 쪽 살집과 손톱 곡률 | 관절 앞뒤에 여유 고리를 둔다. 손등 쪽은 비교적 평평하게, 손끝 바닥은 둥글게 잡는다. 손톱과 마지막 마디가 같이 움직이는지 본다. |
| 손목에서 끊긴다 | 소매를 끄고 손등에서 전완까지, 다시 켜고 소맷속 | 손목 단면과 회전축을 맞춘 뒤 실제로 연결하거나 의도한 가림을 확인한다. 중립과 손목을 비튼 상태 모두 본다. |

다섯 손가락을 가진 손의 예다. 장갑, 기계 손, 다른 손가락 수나 과장된 체형에는 원화와 기능에 맞는 연결을 직접 설계한다.

## 측정치로 새 메시 만들기

[hand-study.json](../assets/hand-study.json)은 **가상의 연습 치수**다. 작업 폴더에 복사한 뒤 해당 시트의 치수로 바꾼다. 모델이나 사용자별 수치는 필요 없다. [hand_cage.py](../scripts/hand_cage.py)는 이 값으로 손바닥부터 손가락 사이, 엄지, 손톱 경계까지 정점을 공유하는 메시를 만든다.

- 손목 중심이 원점이다. 검지에서 새끼 쪽이 +X, 손끝이 +Z, 손바닥을 향해 나오는 방향이 −Y다. L·R은 인물 기준이다. 입력은 같은 축을 쓰고 R은 도구가 X를 반전해 면 순서를 고친다. 좌우가 다르면 각 손을 따로 측정한다.
- `wrist`는 손목 전체 폭·두께, `cuff`는 손목 아래로 연장할 길이다. `width`와 `depth`는 각 손가락 뿌리의 전체 폭과 두께다. 기본 단위는 mm다. `dorsal`은 그 손가락의 손톱 쪽 방향 벡터다.
- 긴 네 손가락의 `points`는 손허리손가락관절(MCP) → 첫째 마디 사이 관절(PIP) → 끝마디 관절(DIP) → 끝이다. 엄지는 손목 쪽 관절(CMC) → MCP → IP → 끝이다. 접힌 포즈의 투영 길이 대신 펼친 치수로 시작한다.
- `web`은 마디 두께에 비례하는 손가락 사이 높이, `cup`은 손목 두께에 비례하는 손바닥 오목함이다. 단면·손금·손톱·힘줄의 개별 조각은 편집용 메시에서 다듬는다.

Blender의 작업 스크립트에서 `scripts_dir`과 `work`를 실제 경로로 둔다.

```python
import json, sys
from pathlib import Path
sys.path.insert(0, str(scripts_dir))
from hand_cage import measurements, build_hand, landmarks, bind_preview, pose_preview

digits, palm = measurements(Path(work) / "hand.json")
side = "L"
hand = build_hand("Palm.L", digits, side=side, **palm)
# 배치한 뒤에는 bpy.context.view_layer.update()를 먼저 호출한다.
points = landmarks(digits, side, hand.matrix_world)
(Path(work) / "rest_L.json").write_text(json.dumps(points), encoding="utf8")
# 형상 검수를 끝낸 뒤 별도 시험본에만 독립 리그를 붙인다.
rig = bind_preview(hand, digits, side)
pose_preview(rig, side, {"Index": (16, 25, 10)}, spread={"Thumb": -8})
pose_preview(rig, side, {})  # 중립으로 복귀
```

- 재질을 줄 때는 `materials=(skin, nail, rim)` 순서다. `nails=False`이면 피부 한 개만 준다. `levels=0`은 원래의 조형용 메시, `cap=False`는 전완에 연결할 손목 둘레 30개 정점을 열어 둔다. 새로 만든 형상에는 UV를 따로 편다.
- 독립 리그에서 굽힘은 중립 기준 도 단위다. `spread`와 `twist`는 첫 관절의 벌림과 비틀림이다. 손가락별로 다른 속도와 범위를 잡는다. 검지가 들어갈 공간을 비운 다음 엄지가 바깥을 돌아 닫히게 한다. 쥐기 0·중간·끝과 되돌리기에서 끼임을 본다.
- 몸에 붙일 때는 손목 단면을 먼저 맞춘다. `Hand.L`, `Index.01.L` … `Thumb.03.L` 그룹을 실제 본 이름에 대응시키고 축·롤과 중립을 일치시킨다. 팔 리그에 스킨을 연결하고 변형 뒤에 세분화를 둔다. 독립 리그와 본체를 동시에 적용하지 않는다.
- 동작 시트가 있으면 펼침, 손 흔들기, V, 쥐기, 소품 집기 중 해당 동작을 재현한다. 소품을 쥘 때는 손끝보다 접촉면을 먼저 맞춘다. 주먹에서 손가락이 떠 보이면 아래 방법으로 간격을 추적한다.

## 각도별 검수와 접촉

[실행 경로 설정](review.md)을 사용한다. 한 손과 해당 손톱만 남긴다. [hand_review.py](../scripts/hand_review.py)는 손목 → 중지 뿌리를 세로로 세우고 손바닥, 엄지 쪽 사선·측면, 손등, 새끼 쪽 측면·사선을 각각 찍는다. 반대 손과 옷이 카메라를 막지 않는다.

```powershell
$hand = Join-Path $tools 'hand_review.py'
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P $hand -- rest.blend --side L --only 'Palm.L' --landmarks rest_L.json --span 3 --out review/restL
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P $hand -- posed.blend --side L --only 'Palm.L' --rig 'Palm.L rig' --check 'Palm.L' 'Palm.L' --span 3 --out review/posedL
python "$tools/compare_views.py" review/restL review/posedL --labels '중립' '쥐기' --out review/grip.html
```

`--landmarks`에는 현재 자세의 월드 좌표 `wrist, index, middle, little` 네 점을 넣는다. `--rig`는 현재 평가된 손목 본과 검지·중지·새끼 첫 본의 시작점을 읽는다. 이름이 다르면 `--bones Wrist IndexBase MiddleBase PinkyBase` 순서로 지정한다. 분리된 손톱은 `--only`를 추가한다. 전신이 하나의 메시라면 작업용 사본에서 손을 따로 분리하거나 손만 보이게 마스크를 씌운다.

`--span`과 `--offset`의 단위는 손목에서 중지 뿌리까지 길이다. 잘림 경고가 뜨면 두 버전 모두 다시 찍는다. 실제 손 크기는 전신 구도에서도 대조한다. 서로 다른 리그에서 본 시작점이 해부학적으로 다르면 두 버전 모두 동일한 위치를 수동 표기한다.

```python
from mesh_audit import Surface
snapshot = Surface(hand)  # 자세를 바꿀 때마다 새로 평가한다.
print(snapshot.contacts())
print(snapshot.gap(["Index.03.L"], ["Hand.L"]))
```

`gap`은 첫 그룹 우세 정점에서 두 번째 그룹 우세 면까지 표본 중 최솟값이다. 단위는 장면 좌표다. 손톱이나 옆면이 가장 가깝게 잡힐 수도 있다. [교차 후보](review.md)와 함께 읽고 손끝 안쪽, 손바닥의 눌림, 소품 접점을 확대해서 최종 판단한다. 마지막에는 양손을 전신에 되돌려 방송 크기와 GLB에서도 확인한다.

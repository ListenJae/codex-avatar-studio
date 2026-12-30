# 손의 형상부터 확정하기

[English](hands.en.md) · [한국어 작업 순서](../SKILL.md)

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
- 몸에 붙일 때는 손목 단면을 먼저 맞춘다. `Hand.L`, `Index.01.L` … `Thumb.03.L` 그룹을 실제 본 이름에 대응시키고 축·롤과 중립을 일치시킨다. 팔 리그에 스킨을 연결한다. 내보낼 때 세분화를 먼저 적용하면 편집본에서도 세분화 뒤에 관절 변형을 둔 사본을 시험한다. 변형 후 매끈하게 만드는 방식과 접힘이 다르다. 둘 다 움직여 보고 [실제 로더와 맞는 쪽](exchange.md)을 선택한다. 독립 리그와 본체를 동시에 적용하지 않는다.
- 동작 시트가 있으면 펼침, 손 흔들기, V, 쥐기, 소품 집기 중 해당 동작을 재현한다. 소품을 쥘 때는 손끝보다 접촉면을 먼저 맞춘다. 주먹에서 손가락이 떠 보이면 아래 방법으로 간격을 추적한다.

## 엄지 뿌리와 짧은 손가락의 치수 보정

검지 쪽 손바닥이 길고 엄지 첫마디가 낮으면 엄지와 검지 사이 골이 갈라져 보일 수 있다. 엄지의 축과 손바닥의 접합 높이를 따로 맞춘다. 겹친 면이 없더라도 손등 사선에서 깊은 주름이나 눌림이 보이면 해당 단면을 고친다.

- 선택 입력 `thumb_socket`은 손목 중심에서 잰 엄지 접합부 아래·위의 Z 높이다. 예를 들어 `[14,46]`이면 손목에서 14~46 mm 구간에 엄지 뿌리의 높이를 배치한다. 손바닥 측면에서 자유로이 나오는 첫마디의 위치와 두께를 보고 조정한다. 높이는 손목보다 위, 검지 뿌리보다 아래다.
- 긴 손가락의 `digits.Index.diameters`에 `[[15,16],[13,14],[11,12]]`처럼 첫 관절, 끝 관절, 끝 살집의 전체 폭과 두께를 순서대로 넣을 수 있다. 엄지에서는 MCP, IP, 끝 살집 순서다. 뿌리는 기존 `width`와 `depth`가 결정한다. 생략한 손가락은 기본 비례를 따른다.
- 이 값은 조형용 단면의 목표다. 실제 겉면 치수에는 단면 각도, 둥글림과 세분화가 영향을 준다. 옆면의 엄지 뿌리, 손바닥에서 보이는 골의 깊이, 구부릴 때의 손가락 패드 간격을 다시 확인한다.

## 손가락 단면과 손바닥

곡선에서 뼈의 길이를 잡은 다음 살집과 두께를 조절한다. `hand_cage.reshape`는 손바닥까지 한 덩어리인 편집용 메시를 유지하며 바꾼다. 본과 그룹 이름을 바꾸거나 셰이프 키를 붙이기 전에 실행한다. 예제는 손끝의 폭을 줄이고 지문 쪽을 내민다. 필요량은 원화와 양쪽 옆면 렌더에서 읽는다.

```python
from hand_cage import reshape

def refine(s):
    if not s.digit:
        return  # 손바닥은 원래대로 둔다
    f = max(0., min(1., (s.station - 2.35) / .5))
    d = digits[s.digit]
    h = (s.point - s.center).dot(s.normal)/d.depth
    pad = f * max(0., min(1., -2*h))
    return s.offset(width=1.-.06*f, depth=1.-.035*f,
                    lift=-.028*d.depth*pad, straighten=.18*f)

reshape(hand, digits, refine, side)
```

- `point`는 좌우 반전 전 좌표다. R을 작업할 때도 같은 축에서 수정한다. `palm`은 손바닥 가중치, `station`은 뿌리 0, 중간 관절 1·2, 끝 3이다. `center`는 해당 위치의 중심선, `chord`는 두 관절을 직선으로 이은 점이다. 손바닥만 지배하는 정점에는 이 값이 없다.
- `normal`은 손톱 방향, `lateral`은 단면의 가로 방향이다. `offset`의 폭·두께는 배율, `lift`는 입력과 같은 길이 단위다. `straighten`은 곡선을 직선으로 펴는 비중이다. 손톱도 같은 단면에서 움직인다. 한 부위를 과하게 줄여 관절 고리가 뒤집히지 않게 한다.
- 엄지와 검지 사이에 직각 모서리가 남으면 두 뿌리를 잇는 **안장 모양의 곡면**을 먼저 수정한다. 안쪽 골의 정점과 이웃 한두 줄을 천천히 이동한다. 엄지 끝을 밀어 모서리를 감추면 집는 위치가 달라진다. V에서는 펴진 중지와 접힌 약지 사이, 주먹에서는 약지와 새끼의 안쪽 골을 따로 본다.
- 손금은 손바닥을 따라 휘고 손가락 관절 안쪽에서 짧게 끊긴다. 펼친 자세의 손등까지 같은 그늘이 돌면 손등 방향으로 그늘을 줄인다. 손을 쥐었을 때만 생기는 진한 음영은 미리 칠해 고정하지 않는다. 외곽선은 손가락 사이와 손목 안쪽에서 폭을 달리한다.

## 동작 시트에서 방향 가져오기

[hand_pose.py](../scripts/hand_pose.py)는 손가락의 **목표 방향**을 리그의 로컬 회전으로 바꾼다. 중립에서 이미 접힌 손에 추가 굽힘을 주는 `pose_preview`와 입력 의미가 다르다. 마디별 좌표와 손톱 방향을 읽어 쓴다. 먼저 시험용 리그를 중립으로 되돌린다.

```python
import bpy
from hand_pose import curl, through, solve, tracks, at, install

panel = bpy.data.objects.new("Gesture", None)
bpy.context.collection.objects.link(panel)
target = {"Index": curl(-8, 8, 6, 2)}
rot = solve(rig, side, target)
paths = tracks(rot)
install(rig, panel, "Point."+side, paths)
panel["Point."+side] = .5
panel.update_tag()
bpy.context.view_layer.update()
```

- `curl(벌림, 첫째, 둘째, 끝)`은 편 상태가 0도다. 양의 벌림은 새끼 쪽, 양의 굽힘은 손바닥 쪽이다. 엄지·비틀린 손가락은 `through(네_관절점, 세_손톱방향)`을 쓴다. 각 구간의 방향만 취하고 뼈 길이는 유지한다. 입력 좌표는 반전 전 손의 로컬 값이다.
- 전신에서는 `solve(rig, side, target, basis=R, joints=names)`로 바꾼다. `R`은 중립 손 좌표를 아마추어 좌표로 보내는 순수 3×3 회전이다. 반전과 크기 변환을 빼고 `names`에 손가락마다 실제 본 이름을 뿌리부터 세 개씩 넣는다. 손목 자체의 방향은 상위 본이 담당한다.
- 주먹은 엄지가 검지를 돌아가는 중간 목표를 따로 푼다. 같은 뼈 이름을 쓴 `mid`와 `final`이 있으면 `tracks(final, via={k:[(.48,q)] for k,q in mid.items()}, end=finish)`처럼 중간점과 종료 시각을 준다. `finish`에는 일찍 닫혀야 하는 뼈만 `{이름: .9}` 형식으로 넣는다. `at(paths, t)`로 후보를 비교한 뒤 선택한 경로만 설치한다.
- 설치는 제약과 로컬 포즈가 비어 있는 손가락에서 시작한다. 별도 컨트롤 오브젝트에 동작별 속성을 둔다. 한 손에 하나씩 켜고 0으로 돌아와 전환한다. 모두 0이면 수동 FK가 가능하다. 서로 다른 동작이 동시에 들어오는 앱은 순서에 의존해 섞이지 않도록 전환 규칙을 정한다. Blender의 제약과 드라이버는 GLB로 자동 이식되지 않는다.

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

`snapshot.closest(["Index.03.L"], ["Hand.L"])`는 거리와 그 두 지점의 좌표를 돌려준다. 안경테처럼 둘로 나뉜 물체는 `Surface(rim).closest(target=["Index.03.L"], other=snapshot)`으로 테에서 손끝까지 따로 잰다. `gap`은 첫 그룹 우세 정점에서 두 번째 그룹 우세 면까지 표본 중 최솟값이다. 단위는 장면 좌표다. 손톱이나 옆면이 가장 가깝게 잡힐 수도 있다. [교차 후보](review.md)와 함께 읽고 손끝 안쪽, 손바닥의 눌림, 소품 접점을 확대해서 최종 판단한다. 마지막에는 양손을 전신에 되돌려 방송 크기와 GLB에서도 확인한다.

[포즈 경로와 접점 검사](review.md#sweep)를 분리한 손과 전신에 각각 적용한다. 세분화 전후의 스키닝 순서나 물체 변환이 바뀌면 접점도 달라진다. 주먹에서는 엄지와 나머지 손가락, 네 손끝과 손바닥을 각각 확인한다. 소품은 회전하거나 팔을 들었을 때도 같은 지점에 닿는지 확인한다. 0에 가까운 거리라도 가로지름, 반대쪽 접촉, 손톱에 걸린 경우는 렌더와 함께 판단한다.

경량화 후에는 [양방향 표면 대조](exchange.md)로 손목과 마디의 편차가 커진 지점을 확인한다. 고정한 원본이 있으면 실패한 자세의 가림 없는 무채색, 소매를 포함한 실제 재질, 로더의 화면을 나란히 남긴다.

## 손을 폈을 때 남는 그림자

접힌 안쪽의 가림을 정점 색으로 넣으면 펼친 손가락이 한꺼번에 어두워질 수 있다. 손바닥의 주름·손끝 혈색·손톱과 자세에 따라 사라질 그림자를 분리한다. 정지와 손 펴기를 같은 조명에서 비교하고, 가림 효과를 켜고 끄며 두 번 확인한다.

이미 정점 색 노드가 있는 재질에서는 [toon.py](../scripts/toon.py)의 `tint_blend`로 한 색상 연결만 바꿀 수 있다. 좌우가 독립이면 재질도 독립으로 둔다.

```python
from toon import tint_blend

# 해당 손 메시에 두 레이어를 먼저 칠한다. 첫 색상 노드의 Color 출력이 한 곳에 연결되어 있어야 한다.
factor = tint_blend(material, "Relaxed", "Open")
factor.default_value = 1.0
```

- `factor`에 실제 제스처의 영향도나 손가락 펴기 값을 연결한다. 0은 첫 레이어, 1은 두 번째 레이어다. 여러 곱셈 노드가 있을 수 있다. 색상 노드가 연결된 소켓을 추적하고 최종 재질에서 조명이 유지되는지 본다.
- 드라이버 값이 1로 변했다는 사실만으로 색상이 바뀌었다고 판단하지 않는다. 실제 손바닥을 렌더해서 손가락 사이가 열린 뒤에도 이전 자세의 그림자가 남는지 확인한다. 기본 GLB에는 이 노드 제어가 전달되지 않는다. 정지 색상만 쓸 때의 절충이나 앱에서 따로 필요한 처리를 적는다.

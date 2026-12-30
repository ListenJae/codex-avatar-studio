# 시트에서 헤어 흐름을 옮기기

[English](groom.en.md) · [한국어 작업 순서](../SKILL.md)

## 먼저 실루엣을 맞춘다

1. 가르마와 소용돌이, 이마·눈썹·귀·목덜미의 비어 있는 면적을 표시한다. 뿌리에서 방향이 바뀌는 곳, 다른 다발 위로 넘어가는 곳, 끝의 순서로 3D 점을 둔다. 정면 경로에 옆면 깊이를 더하고 위·뒤 사선에서 다시 본다.
2. 앞머리, 관자, 옆머리, 뒤통수, 목덜미와 독립 장식으로 나눠 폭과 두께를 잰다. 같은 색이라도 겹침 순서가 다르면 경로를 나눈다. 좌우를 반전하기 전 가르마, 장식과 색 경계를 다시 확인한다.
3. [큰 다발](modeling.md#surfaces)만 보면서 실루엣을 맞춘다. 두피가 보이면 뿌리 간격과 받침을 먼저 고친다. 덩어리 표면이 튀어나오면 받침을 안으로 줄이고, 끝이 나란하면 길이와 갈라지는 위치를 바꾼다.
4. 시트가 매끈한 조각형인지, 가는 결이 보이는지 판단한다. 결이 필요한 부분에만 가닥을 더한다. 얇은 잔머리가 눈썹과 동공을 잘못 가리지 않는지 실제 방송 크기로 본다.

## 같은 시트 경로에서 두 출력 만들기

[도구](../scripts/strand_groom.py)는 Blender의 NumPy를 쓴다. 예시의 좌표, 전체 폭·두께, 색, 수량과 반지름은 프로젝트에서 정한다. `axis`는 첫 접선에 수직인 너비 방향이다. 경로가 급격히 꺾이거나 꼬이면 해당 구간의 점과 단면을 먼저 보정한다.

```python
from strand_groom import Guide, groom, fibre_palette, portable_lock, strand_material

guide = Guide(points, widths, depths, axis=width_axis)
fibres = groom(guide, count, radius, seed=seed, clumps=12, steps=24)
# 팔레트와 텍스처는 색 영역별로 한 번 만들고 해당 영역의 다발끼리 공유한다.
palette = fibre_palette("Fringe", linear_rgb, sheen=.22)
full = fibres.curves("Fringe full", palette)
draft = fibres.curves("Fringe preview", palette, stride=6)
full.hide_viewport = True
draft.hide_render = True

# 내보내기 전용 컬렉션에서 실행한다. 편집용 가닥과 함께 노출하지 않는다.
swatch = strand_material("Fringe portable", linear_rgb, seed=seed)
body = portable_lock("Fringe shell", guide, [swatch], seed=seed, scale=.9, collection=export)
tips = fibres.wisps("Fringe accents", guide, count=12, width=radius*5,
                    samples=18, material=swatch, collection=export)
```

- `groom`은 경로의 누적 길이를 따라 단면을 옮기고 가까운 뿌리를 작은 묶음으로 빗는다. `count`는 해당 경로의 총 가닥 수다. 다발별 고정 `seed`를 기록한다. 같은 경로에서 `stride`만 바꾸면 최종 가닥의 부분집합으로 미리 볼 수 있다. 개별 가닥을 직접 조각했다면 다시 생성할 때 그 수정은 별도로 옮긴다.
- 모근은 첫 단면에서 생성된다. 두피에 자동 부착되지 않는다. 뿌리 단면을 두피 안쪽에 놓고 해당 두피와 같은 좌표계에 고정한다. 피부를 변형하면 뿌리가 떨어지지 않게 바인딩한다. 무거운 시뮬레이션을 붙이기 전 머리와 함께 회전·정지시켜 귀, 안경과 옷깃이 지나가는 범위를 확보한다.
- `clumps`가 작으면 큰 갈래로 모인다. `spread`는 끝의 길이 차와 퍼짐, `stray`는 흐름에서 벗어날 가닥의 비율이다. 불규칙한 끝을 모두 같은 폭으로 뿌리지 않는다. 왕관과 뿔의 접점, 앞머리 교차는 주변 가이드의 접선을 따르게 한다.
- `fibre_palette`는 뿌리·중간·끝에 색 변화를 준다. `fill`이 너무 강하면 그림자가 평평해진다. 검정과 흰색을 같은 값으로 확정하지 않는다. 안쪽과 바깥쪽의 밀도·반사·채도를 별도로 본다.
- `portable_lock`은 UV가 있는 열린 메시를 만든다. 뿌리와 끝의 열린 단면이 드러나면 연결하거나 막는다. `wisps`는 실제로 만든 가닥 중 외곽의 일부를 가늘게 메시로 옮긴다. 모서리가 각지면 `samples`와 경로를 조절한다. `strand_material`은 길이를 따라 결이 흐르는 색 텍스처를 내부에 넣는다. 커브 블렌더 셰이더의 광택까지 같아지는 방식은 아니다.
- GLB 복사본에는 필요한 메시만 넣고 두피·머리·가동 본과 묶는다. 내보내기 전후에 같은 각도의 정면, 귀 앞, 위·뒤 사선과 머리 돌리기를 비교한다. 작은 묶음마다 재질과 그림을 새로 만들어 파일 크기가 불어나지 않았는지 확인한다.

장식과 의상 접점, 두 가지 색과 가동을 더 다룰 때는 [헤어와 장식](modeling.md#hair)을 함께 본다.

## 결이 안으로 묻히거나 줄무늬가 생길 때

같은 각도에서 표면만, 가닥만, 둘을 합친 상태를 본다. 결이 커브 단독으로만 보이면 **표면의 실제 단면**을 따라 심는다. 가닥 수를 늘리기 전에 색, 두께, 덩어리 광택과 어느 쪽 면에 놓였는지를 살핀다. 분리한 외곽선이 가닥보다 더 굵은지도 본다.

```python
import numpy as np
from strand_groom import surface_groom, flow_uv, strand_grain

# 예시의 portable_lock은 루프마다 24개 정점이고 끝이 반복되지 않는다.
rings = np.asarray([v.co[:] for v in portable.data.vertices]).reshape(-1, 24, 3)
# 밝기 표본은 링과 같은 순서의 2차원 배열이다. 각 색 영역에서 공유한다.
root_to_tip = np.linspace(.72, 1., len(rings))[:, None]
light = root_to_tip * np.ones(rings.shape[:2])
palette = fibre_palette("Lit locks", linear_rgb, surface_light=True)
top = surface_groom(rings, 650, radius=.00006, seed=seed, steps=30,
                    lift=.00051, spread=.0013, turns=(-.04,.54),
                    stray=.033, grouping=.43, light=light)
detail = top.curves("Fine layer", palette)
preview = top.curves("View layer", palette, stride=7)
detail.hide_viewport = True
preview.hide_render = True
```

- `turns`는 둘레의 한 바퀴를 1로 놓은 구간이다. 머리의 바깥쪽이 어느 열인지 확인한다. 단면 순서와 이음선을 경로 끝까지 유지한다. 오브젝트가 배치된 뒤라면 생성한 가닥에도 같은 변환과 바인딩을 준다.
- `surface_groom`의 `lift`는 표면에서 띄우는 높이, `spread`는 끝의 가로 흩어짐이다. 둘 다 장면 단위를 쓴다. `length_jitter`는 길이 비율이다. 단면 안을 채우는 `groom`의 `spread`는 비율이라는 차이가 있다. `grouping`을 내리면 가닥 사이로 굵은 줄이 생기는 현상이 줄어든다. 흰 머리가 평평해질 때는 섬유의 발광과 다발 표면의 밝기를 따로 확인한다.
- GLB에서 위 방향을 유지하려면 정점이 단면별로 연속된 메시에서 `flow_uv(mesh, 24, seam=.2)`로 이음선을 잇는다. 새 UV 이름은 `Flow`, 뿌리는 V=1이다. `strand_grain(seed=seed)`는 정점색에 곱할 **선형 밝기 배율** 배열이며 첫 행이 뿌리다. 이미지 저장 시 원점과 색 공간을 확인한다. 밝은 값을 1에서 자르지 않도록 텍스처와 정점색에 범위를 나눠 담는다. 결 방향이 한쪽에서 꺾이면 단면의 순서와 UV 이음선을 확인한다.

## 모발 끝과 광택을 가닥별로 나누기

- `light`에 링의 밝기를 선형 배율로 전달하면 각 가닥이 실제로 닿은 위치에서 보간한다. 밝기 배열은 음수 없는 `(단면 수, 둘레 정점 수)`이고, `surface_light=True`인 팔레트가 수신한다. 재질을 다른 가닥과 공유할 때는 모두 `flow_light` 속성이 있는지 확인한다. 표면과 커브 사이에 흰 띠가 생기면 가닥의 발광, 안쪽 그림자와 표면의 윤광 위치를 번갈아 끈다. 옆으로 돌아간 부분에서 밝은 띠가 같은 높이로 이어지지 않도록 한다.
- 갈라진 끝은 같은 뿌리와 길이별 색을 지킨다. 큰 단면의 끝도 먼저 정리한다. 뿌리가 다른 갈래나 얼굴을 따라 일찍 벌어지는 부분은 각각 별도 가이드를 만든다. 아래는 위 코드의 `top.curves`를 부르기 전에 넣는 예다.

```python
# -너비에서 +너비 방향으로 순서대로, 이동은 (폭, 깊이, 끝 접선) 성분이다.
top = top.split_tips(guide,
    [(-.0028, .0008, -.0032), (0., .0011, .0005), (.002, .0015, .003)],
    start=.62, shares=[2, 5, 2], soften=.18)
```

- 이동량은 끝의 단면 기준 장면 단위다. `start`는 갈라짐을 시작할 길이 비율, `shares`는 각 묶음의 상대 가닥 수, `soften`은 인접 묶음 안에서 부드럽게 섞을 비율(0~0.5)이다. 새 가닥 배열을 반환한다. 하나의 채택본에서 다시 만들고 이전 결과에 반복 적용하지 않는다. `wisps`를 만들 때도 이 배열을 쓴다. 머리카락과 메시 잔가닥의 두께, 선택 표본, 보간법이 달라 각각 교차 검사를 한다.
- 중앙 앞머리가 장비에 스치면 해당 묶음의 깊이·끝 편차와 잔가닥 폭을 조절한다. 안경다리나 후드와 회전 중에만 부딪히면 [관성과 접촉 보정](secondary.md)도 시험한다.

## 흰 머리의 잔점과 큰 띠의 광택

개별 모발의 반사가 너무 튀면 같은 카메라에서 큰 다발, 미리보기 가닥, 전체 가닥을 차례로 본다. 머리카락을 추가하면서 색이나 광택선이 사라졌다면 수를 늘리기 전에 바탕의 밝기와 결의 밝기를 맞춘다. 실제 머리카락처럼 보이는 재질은 `fibre_palette`로 시작한다. 셀 채색이 중요한 시트에서는 다발 표면의 법선과 명암 무늬를 가닥마다 옮길 수 있다.

```python
from strand_groom import surface_groom, comb_palette

strand = surface_groom(
    rings, count, radius, seed=seed, lift=lift, spread=spread,
    normals=normals, light=field, tone_group=.76)
palette = comb_palette("Ribbon", stops, light=key_direction)
native = strand.curves("Comb", palette)
```

- `normals`는 `rings`와 같은 순서의 로컬 법선 XYZ다. 뒤집히거나 마주 보는 법선을 한 구간에 넣지 않는다. `field`는 각 점에 곱할 0 이상의 밝기 한 값이다. `tone_group`을 1에 가깝게 하면 인접한 묶음 안에서 색을 공유한다. 가닥 수와 위치가 그대로라 밝기 차만 비교할 수 있다.
- `comb_palette`에는 [큰 다발에 쓴 팔레트](modeling.md)와 같은 순서의 `(법선과 빛의 내적, 선형 RGB)` 목록과 월드 광원 방향을 준다. 가닥의 `flow_normal`, `flow_light` 두 속성이 모두 필요하다. 오브젝트 회전은 반영된다. 이후 다발 자체를 크게 휘면 옮겨 둔 정지 법선과 어긋나므로 양 끝 자세를 확인한다. 미리보기와 최종 렌더의 속성 지원도 따로 본다.
- 광택이 소금처럼 흩어지면 `gains`의 편차를 줄이고 묶음 간의 명암으로 방향을 보인다. 하이라이트가 단색으로 날아가면 밝은 색부터 확인한다. GLB에는 이 노드가 그대로 옮겨지지 않으므로 큰 다발의 UV, 색상과 잔가닥을 함께 확인한다.

## 접촉 확인

- [경로 검사](review.md#sweep)의 계획에 `"fibres":[["View layer*", "Ear.*"], ["View layer*", "Frame"]]`을 더한다. 뷰 레이어에서 보이는 Hair Curves와 메시의 이름 패턴이다. `fibre_hits`는 가닥 중심의 제어점을 선분으로 이은 경로에서 검출된 교차다. 서로 다른 가닥의 끝과 시작은 연결하지 않는다. 장면에 명시적인 반지름이 있으면 아래 여유 검사도 실행한다.
- `"fibre_gap":{"clearance":0, "tolerance":0.00002, "catmull":true}`는 장면 단위로 반지름과 추가 여유를 검사한다. `true`는 양 끝을 한 번 반복하는 열린 균일 Catmull–Rom 곡선, `false`는 선분이다. 실제 유형을 확인해 선택한다. 반지름은 선형 보간하며 비균일 배율은 가장 큰 늘어남 기준이다. `grazes`는 이 범위가 표면에 닿은 구간 수다. `uncertain`은 허용 오차나 탐색 한도 안에서 판단이 남은 후보 수다. 둘 다 접촉 검토 대상으로 남긴다. 완전히 매몰된 뿌리, 렌더러의 세분화와 재질 외피까지 보증하지 않는다. 실제 렌더도 연다.
- 먼저 겉옷·안경과 큰 다발의 교차를 고친다. 귀 뒤로 넘어가는 다발은 중심선뿐 아니라 단면의 가장 가까운 점과 흩어짐 폭까지 고려한다. 그다음 미리보기의 적은 표본으로 가동 범위를 좁힌다. 전체 가닥을 확인할 때는 별도 검사 프로세스에서 해당 객체의 뷰포트 표시를 켠 뒤 평가한다. 검사 실패를 숨기려고 해당 다발을 렌더에서 빼지 않는다.

묶음의 관성과 가닥 끝의 휨을 분리하려면 [가닥별 보조 움직임](secondary.md)을 본다. 카메라 가까이에서 움직일 때는 정지 렌더와 방향을 바꾼 직후를 나란히 본다. 가닥 끝이 길어 보이면 뿌리와 제어점 사이 길이를 직접 확인한다.

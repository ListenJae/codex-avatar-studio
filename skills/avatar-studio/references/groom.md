# 시트에서 헤어 흐름을 옮기기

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

# 경량화와 변형 표면의 대조

[English](exchange.en.md) · [한국어 작업 순서](../SKILL.md)

같은 장면에서 **모델링 원본 → 다시 연 편집본 → 특수 효과를 뺀 정밀 GLB → 방송용 경량 GLB** 순서로 원인을 좁힌다. 실제로 산출한 단계만 비교하면 된다. 매번 입술·눈꺼풀·손목·손바닥·안감·소품의 가려지는 곳까지 확인한다. 포즈가 없는 정점 수와 관절 이름만 같아도 손 모양은 달라질 수 있다.

## 로더가 실제로 보여 주는 모양 읽기

1. 원본에서 정지, 중간 자세, 끝 자세, 복귀를 고른다. 포즈 입력값을 같이 저장한다. 주먹 안쪽과 손목에 집중할 때는 손가락만 굽힌 자세와 팔을 든 자세가 둘 다 필요하다.
2. 대상 앱의 관절·모프에 해당 입력을 적용한다. 먼저 관절의 월드 변환과 모프의 적용값을 원본과 비교한다. 각도 단위, 좌우, 바인드 자세, 올바른 시점의 애니메이션 평가를 먼저 맞춘다.
3. Three.js를 쓰는 프로젝트에서는 [three_surface.mjs](../scripts/three_surface.mjs)로 각 자세의 실제 변형 표면을 따로 읽을 수 있다. Node에서 실행하는 예시다. 로더가 메시 이름의 기호를 바꿀 수 있으므로 실제 객체와 그리기 범위를 확인한다.

```js
import {writeFileSync} from "node:fs";
import {posedPly} from "./three_surface.mjs";

applyPose(params);
scene.updateMatrixWorld(true);
writeFileSync("grip.ply", posedPly([hand, nails]), {flag:"wx"});
```

일반 삼각형 메시와 SkinnedMesh를 지원한다. 인스턴스, 부분 그리기, GPU 전용 정점 효과는 제외한다. 월드 좌표와 Blender 축 변환이 적용된다. 단위와 원점은 변환하지 않는다. 지오메트리만 담은 작은 작업용 PLY라서 색과 선은 로더의 실제 렌더에서 본다.

한 번의 그리기에 여러 부품을 합쳤다면, 내보낼 때 각 부품의 시작 정점 번호와 정점 수를 기록한다. 경량화 후에는 바뀐 번호와 수를 저장한다. 독립된 연속 구간은 `posedPly([{mesh:batch, first, count}])`로 꺼낼 수 있다. 범위를 가로지르는 삼각형이 있으면 중단한다. 이때 손이나 팔을 임의로 자르지 말고 원래 부품이나 같은 경계의 면을 선택한다.

4. 같은 포즈의 Blender에서 비교할 부위만 고른다. 한 손의 손톱까지 본다면 반대편 파일에서도 해당 손톱을 포함한다. 얼굴과 목처럼 최단 거리가 다른 부위로 새기 쉬운 곳은 영역을 더 좁힌다.

```python
from mesh_audit import physical
from surface_fit import Sample

with physical(meshes):
    native = Sample.evaluated(meshes)
web = Sample.ply("grip.ply")
distances = native.compare(web)
for direction, row in distances.items():
    print(direction, row["p95"], row["maximum"], row["start"], row["end"])
```

[측정 도구](../scripts/surface_fit.py)는 정점과 삼각형 무게중심에서 상대편 표면까지의 **가장 가까운 거리**를 양방향으로 구한다. 두 파일의 인덱스 수가 달라도 된다. 정점 대응 오차, 부호 있는 간격, 정확한 최대거리나 닮은 정도는 아니다. 장면 단위로 보고하고 작은 이상치도 가장 큰 차이가 난 좌표에서 확대한다. `centroids=False`는 정점만 검사한다. 실제 교차 여부는 [별도 검사](review.md)를 병행한다.

## 위치가 달라진 원인에 따라 수정하기

| 관찰 | 대처 |
| --- | --- |
| 정지부터 일정하게 밀림 | 부모 변환·단위·축·바인드 자세, 중립 모프를 다시 맞춘다. 대조 과정에서 자동 정렬하면 이 오류가 숨는다. |
| 굽히면 같은 손목에서만 차이가 커짐 | 손 연결부에서 잘린 가중치, 체적 보존, 보간과 스키닝 순서를 확인한다. 복제한 손에서 세분화를 먼저 적용한 뒤 스키닝하고 같은 주먹·브이·팔 올림을 재검사한다. 채택 전 관통과 손톱을 다시 본다. |
| 옷의 안감이나 장식이 팔을 들 때만 뚫림 | 반올림한 가중치가 얇은 단면에서 갑자기 달라지는지, 변형 후 세분화와 세분화 후 변형을 바꿔도 괜찮은지 본다. 최종 정점 위치에서 원래의 부드러운 가중치 함수를 다시 평가하고 저장 직전에만 양자화해 본다. 겉감과 안감, 장식을 각각 추적한다. |
| 입술·눈꺼풀이 한쪽만 벌어짐 | 희소 모프의 원본 인덱스, 목표별 정점 대응, 보정 키의 이중 적용을 확인한다. |
| 경량판에서만 문제 | 이미 줄인 파일을 다시 줄이지 않는다. 원본에서 그 접점과 관절 주위를 고정하고 분할 수를 재분배한다. 손끝·안경과 선 외피의 변형을 따로 확인한다. |

## 굽힐 때 뒤집히는 사각형

작은 손가락 사이에서 팔을 굽힐 때만 관통하면 사각형이 어느 대각선으로 나뉘었는지 본다. Blender는 형태에 따라 분할이 바뀔 수 있다. 내보낸 인덱스는 고정된다. [triangle_fit.py](../scripts/triangle_fit.py)는 같은 점 순서의 여러 자세에서 두 후보의 가장 불리한 순간을 비교한다. NumPy가 포함된 Blender에서 사용한다.

```python
from triangle_fit import split_quads
indices, loops, quality = split_quads(quads, [rest_xyz, half_xyz, fist_xyz])
corner_uv = source_uv.reshape(-1, 2)[loops]
```

- `quads`는 N×4 원래 정점 번호다. `indices`는 2N×3 정점 번호이고 `loops`는 전달한 사각형의 모서리를 행 순으로 펼친 번호다. 모서리별 UV·색·법선이 있으면 같이 바꾼다. 삼각형을 섞어 줄 때는 해당 사각형만 분리한 뒤 원래의 면과 슬롯 순서로 되돌린다.
- `quality`는 두 면의 방향과 가늘고 납작한 정도를 비교하는 값이다. 0 이하는 방향 차가 90° 이상이거나 면적이 사라진 후보다. 단면과 가중치를 먼저 조정한다. 양수여도 떨어진 두 부분이 관통할 수 있다. 정점과 최종 인덱스를 로더에서 다시 검사한다.

## 자세를 반영해 삼각형 줄이기

선택 사항이다. 기존 프로젝트에 `meshoptimizer`의 MeshoptSimplifier가 있다면 [mesh_budget.mjs](../scripts/mesh_budget.mjs)를 사용할 수 있다. 0.24에서 검증했다. 독립 삼각형 인덱스와 빈틈 없이 배열한 각 속성을 준비한다. 아래 예시는 같은 메시를 매번 새 포즈로 평가하는 상황이다.

```js
import {MeshoptSimplifier as S} from "meshoptimizer";
import {reduceTriangles, selectRows, poseFeatures} from "./mesh_budget.mjs";
import {worldPositions} from "./three_surface.mjs";
await S.ready;
const sample = pose => {
  applyPose(pose);
  scene.updateMatrixWorld(true);
  return worldPositions(mesh);
};
const rest = sample(neutral);
const posed = [halfGrip, fist, raisedWave].map(sample);
sample(neutral);
const plan = reduceTriangles(S, {
  indices, positions, locks,
  attributes: [{data:normals, width:3, weight:.1}, ...poseFeatures(rest, posed)],
  fraction:.55, maxError:.01, lockBorder:true
});
const result = {indices:plan.indices, position:selectRows(positions, 3, plan.source),
                joints:selectRows(joints, 4, plan.source)};
```

- `indices`는 Uint32Array, `positions`와 변형 샘플은 Float32Array다. 같은 정점 순서를 유지한다. 나열한 포즈의 상대 변위를 정규화해서 추가 속성으로 삼는다. 포즈마다 3열을 사용하며 전체 속성은 최대 32열이다. 두꺼운 손목과 손톱 경계처럼 보존할 점은 `locks`의 해당 칸을 1로 둔다. 나머지는 0인 Uint8Array다.
- 출력은 원래 정점을 선택한 결과다. **모든** 속성, 펼쳐 놓은 모프, 별도 조명·색상 표에도 똑같은 `source`를 적용한다. 축소 후 범위, 희소 인덱스와 정점 수를 다시 계산한다. 역방향 외피가 별도 메시라면 대응을 먼저 확인한다.
- 매끄러운 피부에서 축소 후만 접히면 `foldPins(indices, [rest, ...posed], plan)`으로 원래 정점에 대응하는 추가 마스크를 얻는다. 인접 면의 평균 방향과 크게 다르거나 납작해진 면 주위에 1이 표시된다. 기존 고정점과 합쳐 원본에서 다시 축소한다. 단단한 금속이나 날카로운 이음선에서는 정상적인 꺾임도 잡히므로 부위를 구분한다. 추가할 고정점이 없거나 목표에 맞는 결과가 나오면 멈춘다. 여전히 잘못 접히면 그 부위는 정밀 형상을 유지하고 원인을 수정한다.
- 비율과 오차 인자는 실험값이다. 실제 오차는 다시 로드한 파일에서 측정한다. 목표가 성능이면 파일 크기와 삼각형 외에도 해당 앱에서 프레임 시간과 메모리를 확인한다.

## 옷감이 축소된 뒤 뚫리는 경우

정밀판의 같은 자세에서 먼저 검사한다. 정밀판도 잘못되었다면 원래 패턴·간격·가중치부터 수정한다. 경량판에만 교차가 생기면 문제가 생긴 두 면을 정지 자세에서 찾아 해당 주변을 보존한다.

```python
import numpy as np
from surface_fit import Sample

# 같은 경량판, 같은 부품의 두 자세. 원본과 경량판의 면 번호를 섞지 않는다.
rest = Sample.ply("rest_panel.ply")
bent = Sample.ply("bent_panel.ply")
other = Sample.ply("bent_sleeve.ply")
assert np.array_equal(rest.f, bent.f)
pairs = bent.tree.overlap(other.tree)
balls = rest.protect([a for a, b in pairs], expand=1.2, margin=local_margin)
```

`balls`는 중심 XYZ와 반지름을 묶은 배열이며 JSON으로 저장할 수 있다. 상대편도 별도로 계산한다. 같은 부품 내부라면 `bent.topology(limit=None)`의 `other_examples` 양쪽 번호로 시작한다. 이음선 후보인 `coincident_corner_pairs`도 실제 접촉일 수 있으므로 원래 면과 UV를 대조한다. `local_margin`은 정지 자세에서 보존할 주변 폭이다. 가늘고 긴 삼각형은 반지름이 커지므로 보호 구역을 다시 확인한다.

```js
import {regionPins} from "./mesh_budget.mjs";
const extra = regionPins(denseRestXYZ, balls);
for (let i=0; i<extra.length; i++) locks[i] |= extra[i];
```

- `denseRestXYZ`는 축소 **전**의 정지 좌표다. PLY가 Blender 월드 좌표라면 `worldPositions(denseMesh, {toBlender:true})`를 사용한다. 단위와 축이 같은지 확인한다. 원래 부위 경계 안에서만 마스크를 적용한다.
- 고정점이 늘어난 만큼 삼각형 예산도 늘린다. 예를 들어 기존 비율이 `fraction`이고 고정점 비율이 `share`이면 `share + (1-share)*fraction`부터 시험한다. 전체 개수를 고정하면 나머지 구역이 더 심하게 찌그러질 수 있다.
- 여러 자세를 합쳐 원본에서 다시 줄인다. 이전에 통과한 부위도 매번 재검사한다. 정지 및 양 끝에서는 통과하고 중간 자세에서 걸릴 수 있다. 삼각형이 움직이는 동안 접촉이 없다는 보증은 아니므로 연속 재생에서도 본다.

### 겹치는 부위가 많을 때

같은 내보내기에서 여러 자세를 채집했다면 `ContactSweep`으로 같은 부위의 면 번호가 유지되는지, 움직여야 할 부위가 바뀌었는지 함께 확인한다. `check`의 파일은 각 부위의 역방향 선화를 제외한 `posedPly` 결과다.

```python
from surface_fit import Sample, ContactSweep

def read_pose(pose):
    return {k: Sample.ply(f"check/{pose}_{k}.ply") for k in ("sleeve", "cloak")}

rest = read_pose("neutral")
test = ContactSweep(rest, [("sleeve", "sleeve"), ("cloak", "cloak"), ("sleeve", "cloak")])
test.test("neutral", rest)
for pose in ("raise25", "raise50", "raise75", "raise100"):
    for row in test.test(pose, read_pose(pose), moving=["sleeve"], epsilon=1e-5):
        if row["pairs"]:
            print(pose, row)
balls_per_part = test.protect(expand=1.2, margin=local_margin)
```

- 같은 부위를 두 번 쓰면 정점 번호를 공유하는 이웃 면을 제외한 자기 교차를 센다. `pairs`는 후보 전체다. 그중 **정지와 현재 자세에서 같은 두 정점 번호의 좌표가 양쪽 모두 일치**한 쌍은 `shared_corners`에 따로 센다. 굽혔을 때 처음 맞닿은 손끝은 이음선으로 취급하지 않는다. 서로 다른 부위 사이는 이 구분 없이 전부 센다.
- `test.frames`에는 자세별 집계와 예시가 남는다. 자세별 숫자가 0이 아니면 예시의 위치와 원래 위상을 확인한다. `test.protect()`는 양쪽 면의 정지 좌표를 모으며 기본적으로 `shared_corners`를 제외한다. 해당 쌍도 보존하려면 `include_corners=True`를 준다. 한 번의 보정으로 끝난다는 보장은 없다.
- 이동량 검사는 정지 대비 부위가 움직였는지만 본다. 부모의 이동만으로도 통과하므로 [관절별 회전과 복귀](review.md#sweep)도 확인한다. 고정 접합부나 정확히 같은 평면에서 겹치는 면, 표본 사이의 순간 접촉은 별도 단면 검사와 실제 렌더로 판정한다.

### 움직이는 부착물과 접합부

시작부터 연결된 끈과 옷처럼 일부만 겹쳐야 하는 두 물체에는 [연결부 지정](review.md#연결부와-다른-관통을-분리하기)을 그대로 쓸 수 있다. 아래 이름과 좌표는 예시다. `posedPly`가 돌려준 좌표계에서 정지 자세를 열고 정한다.

```python
zone = dict(a="cord", b="coat", center=[0, .08, .87], radius=.025)
test = ContactSweep(rest, [("cord", "coat")], attachments=[zone])
row, = test.test("bend", bent, moving=["cord"])
print(row["pairs"], row["outside_attachment"], row["outside_examples"])
```

연결부는 처음 두 물체에서 구 안에 **완전히 들어간 면**으로 고정된다. 다른 부위가 움직여 그 자리에 오면 계속 검출한다. 구가 한쪽 메시 전체를 덮거나, 처음 교차하는 쌍이 안에 없으면 중단한다. 같은 연결부 안쪽에서 새로 생기는 접촉은 따로 구분할 수 없다. `protect()`에는 연결부도 포함한다.

경량판에서만 바깥 교차가 늘면 문제 삼각형을 정지 좌표로 되돌려 본다. 긴 면 하나가 부착부 밖까지 뻗었는지, 잘못된 부위가 실제로 뚫렸는지 확인한다. 판정 반경은 그대로 두고 `regionPins`로 양쪽의 **보존 반경**만 넓혀 줄이기 전 면을 더 남긴다. 목과 옷깃처럼 가까운 두 표면은 경량화 직전의 모양도 비교한다. 내보내기 전에 이미 한쪽을 줄였다면 그 단계를 먼저 고친다. 고개를 좌우로 기울이고, 돌리고, 숙이는 동작을 섞어 본 뒤 양쪽 모두 복귀시키고 확인한다.

### 내보낸 면 수와 다시 불러온 면 수가 다를 때

재질별 분리나 관절 표시용 도형이 개수에 영향을 줄 수 있다. 같은 메시의 삼각형을 비교하고, 선택한 장면에 실제로 연결된 스킨과 가져오기 도구가 만든 보조 물체를 구분한다. [check_glb.py](../scripts/check_glb.py)의 `--deep`에서 `geometry.indexOverlaps`도 확인한다.

- 인덱스가 있는 삼각형 목록마다 같은 세 정점 번호를 다시 쓴 횟수가 `repeated`다. 최초 면과 반대 방향인 것은 그중 `reversed`개다. 한 삼각형 자체에 같은 번호가 들어가면 `degenerate`로 따로 센다. 예시의 면 번호는 해당 목록에서 0부터 센다.
- 면을 양쪽으로 의도해서 만든 경우도 있어 이 값만으로 형식 오류를 내지 않는다. 서로 다른 번호에 같은 좌표를 쓴 면, 다른 재질 묶음끼리의 겹침 또는 스트립과 팬은 이 검사로 알 수 없다.
- 축소 전에는 없었던 역방향 중복이면 얇은 두께가 한 평면으로 접혔는지 확인한다. 한쪽을 지우면 반대쪽이 보이지 않을 수 있다. [mesh_budget.mjs](../scripts/mesh_budget.mjs)로 원본 인접점을 고정하고 원래 삼각형에서 다시 축소한다.

```js
import {duplicatePins, reduceTriangles} from "./mesh_budget.mjs";

const count = input.positions.length / 3;
const report = duplicatePins(input.indices, count, plan, {rings: 2});
if (report.repeated) {
  const locks = input.locks?.slice() ?? new Uint8Array(count);
  for (let i = 0; i < count; i++) locks[i] |= report.locks[i];
  plan = reduceTriangles(simplifier, {...input, locks});
}
if (duplicatePins(input.indices, count, plan).repeated) {
  throw Error("Inspect the original layer and retain more of its geometry");
}
```

`plan`은 앞서 얻은 축소 결과다. `rings`는 지목된 정점에서 원본의 면을 따라 몇 단계까지 고정할지 정한다. 새 정점 표에 스킨·모프·색상·UV를 다시 매핑하고, 이전에 통과한 손·옷·부착물도 다시 불러와 같은 경로에서 확인한다.

### 한 부위를 고정한 뒤 다른 부위가 망가질 때

한 묶음 안에 겹옷이나 금속 부품이 여러 개 있으면 고정점을 늘려 축소할 때 다른 부위에 쓰일 면 수까지 바뀐다. **이미 검사한 판에서 독립된 부품만 원래 해상도로 복구**할 수 있다. 전체의 면 수는 그만큼 늘어난다.

```js
import {restoreParts, selectRows} from "./mesh_budget.mjs";

// ranges는 원래 정점의 시작 행과 행 수를 담은 배열이다.
// 한 부품의 색상이나 재질 때문에 여러 구간으로 나뉘었으면 모두 포함한다.
const ranges = pieces.filter(part => restoreNames.has(part.name));
const result = restoreParts(indices, positions.length / 3, plan, ranges);
const xyz = selectRows(positions, 3, result.source);
```

`plan`은 이전 `reduceTriangles` 결과다. 원본과 경량판에서 각각 삼각형이 선택 경계를 가로지르면 중단한다. 붙어 있는 손가락이나 천 한가운데를 잘라 붙이지 않는다. 되돌린 삼각형은 목록 끝에 붙는다. 동일 재질의 단일 삼각형 목록에서만 사용하고 모든 속성과 구간 표를 다시 매핑한다. `restored`는 되돌린 원본 면 수이고 `error`는 남겨 둔 경량판의 이전 추정치다. 정밀 부품과 이웃 천 사이가 달라지므로 **같은 포즈 경로 전체**를 실제 로더에서 다시 검사한다.

## 관절은 맞고 옷이나 장식만 어긋날 때

같은 포즈의 편집본과 가장 정밀한 GLB를 비교한다. 경량화하기 전부터 차이가 큰 면을 찾는다. Blender의 Armature가 Subdivision이나 Solidify 앞에 있을 때는 변형한 뒤 새로운 점을 만든다. 최종 삼각형을 스킨으로 움직이면 점을 먼저 만든 뒤 관절을 적용한다. 같은 가중치를 넘겨도 두 순서의 결과가 다를 수 있다.

1. 좌표계, 바인드 행렬, 관절 회전, 스케일과 보정 키 적용 순서를 먼저 맞춘다. 기본 자세부터 어긋난 상태에서 가중치로 덮지 않는다. 원인이 소품의 힌지라면 그 축부터 바로잡는다.
2. 고정한 정점에 대해 여러 자세의 변형 전후 좌표를 채집한다. 제자리, 왼쪽, 오른쪽, 동작 중간과 끝을 포함한다. **같은 점·같은 순서**로 대응할 수 있어야 한다. 줄인 모델의 최근접 점을 그대로 대응점으로 쓰지 않는다. 필요한 메시만 출력용 사본에서 처리한다.
3. 네 개 이하의 관련 관절이 공유되는 구역은 [pose_weights.py](../scripts/pose_weights.py)의 `fit`으로 0 이상, 합 1인 선형 스킨 가중치를 구할 수 있다. 새 관절을 고르지 않는다. 다른 팔 쪽 관절이 들어가지 않게 좌우를 나눈다.

```python
from pose_weights import fit

# P개 자세, N개 정점, K개 관절. 모든 수치는 같은 기준 공간에 둔다.
# before[P,N,3]에는 해당 자세에 필요한 모프가 이미 들어 있어야 한다.
# after[P,N,3]는 편집본에서 채집한 위치다. prior[N,K]는 원래 가중치다.
# skin[P,K,4,4]는 역바인드까지 포함해 열벡터를 변형하는 아핀 행렬이다.
weights = fit(before, after, skin, prior, stiffness=control_length)
```

- 메시와 리그의 변환이 모두 단위행렬이고 포즈 뼈가 같은 아마추어 공간에 있을 때 한 뼈의 행렬은 `bone.matrix @ bone.bone.matrix_local.inverted()`다. 다른 좌표계에서는 앞뒤 변환까지 넣는다.
- `control_length`는 원래의 가중치를 유지할 강도를 **길이** 단위로 정한다. 평균 제곱 위치 차이에 이 길이의 제곱과 가중치 변화량 제곱의 곱을 더한다. 값을 올리면 원래 분포 쪽으로 간다. 샘플에서 전혀 달라지지 않는 관절의 비율을 추정할 수는 없다.
- 여러 자세를 따로 남겨서 보정에 쓰지 않는다. 이 자세에서 같은 정점의 거리와 양방향 표면 거리, 이음선, 테두리와 안감을 확인한다. 정점별 최적화라서 이웃 면이 다른 방향으로 접힐 수 있다. 양자화·경량화 후 재검사하고, 중간 자세에서 손을 뚫는다면 원래 가중치 또는 별도 보정 키로 돌아간다.

## 줄인 뒤에만 생기는 검은 점과 구멍

정밀판과 경량판을 **같은 로더·배율·자세·광원·재질·해상도**로 투명 PNG에 그린다. 두 판의 외곽선을 각각 끄고 다시 본다. 외곽선을 꺼도 앞코나 소매에 점이 남는다면 안쪽의 어두운 면이 겉면을 뚫었는지, 장식과 받침이 달라진 부분이 있는지 분리해서 확인한다. 외곽선을 제거했을 때만 사라지면 원본과 외피에서 삼각형을 축소하는 순서, 간격, 스킨과 모프의 대응을 확인한다.

[render_delta.py](../scripts/render_delta.py)는 Pillow로 기준 PNG의 불투명한 부분 안에서 어두워지거나 투명해진 덩어리의 위치를 찾는다.

```powershell
python (Join-Path $tools 'render_delta.py') dense.png reduced.png --out spots.json --drop 18 --area 4
```

- `--box 80 120 720 660`으로 왼쪽·위·오른쪽·아래 픽셀 좌표를 지정해 검사할 수 있다. 오른쪽과 아래는 포함하지 않는다. 전체 그림의 왼쪽 위가 원점이다. `--inset`은 외곽에서 무시할 폭이며 기본 2픽셀이다.
- `dark`는 기준과 후보의 알파가 모두 250 이상이고, 8비트 명도 차이가 지정값 이상인 영역이다. `missing`은 250 이상에서 127 이하로 내려간 영역이다. 대각선을 포함해 연결된 픽셀 중 최소 면적을 넘거나 같은 것만 센다. 카메라 이동과 광택이나 그림자의 변화도 잡힌다. 후보 상자 안의 원본과 축소본을 직접 연다.
- 메시별로 비율을 바꾸거나 얇은 겹을 묶어서 원래 삼각형을 보존한다. 같은 구도와 사선에서 결과를 다시 확인한다. 서로 다르게 모델링된 캐릭터나 원화와의 유사도를 계산하는 용도로 쓰지 않는다.

<a id="clips"></a>

## 별도 제어 코드가 없는 뷰어에서 동작 확인하기

정적 리그를 전달한 뒤 앱에서 팔과 눈이 안 움직이면 우선 재생 가능한 애니메이션이 있는지 확인한다. 사용자 속성, 드라이버, 보조 움직임은 GLB의 재생 클립으로 자동 변환되지 않는다. [pose-clips.mjs](../scripts/pose-clips.mjs)는 실제 내보낸 리그에서 읽은 로컬 이동·회전·크기와 표정 가중치를 glTF 2.0 애니메이션으로 저장한다. **중립 방송용 파일과 동작 예제 파일을 따로 만든다.** 트래킹과 예제 애니메이션이 같은 본을 동시에 덮어쓰지 않게 한다.

1. Three.js 등에서 GLB를 연다. [연속 동작 비교](review.md#take)의 입력을 첫 프레임부터 같은 간격으로 전달한다. 각 프레임의 기본 자세, 표정 혼합과 관성을 전부 계산한 후 값을 복사한다. 첫 시점은 0초다. 길이 2초에 초당 30개 간격이면 끝점까지 61개 표본이다.
2. 노드 번호는 원본 glTF의 `nodes` 인덱스다. 스킨의 관절 순번과 다를 수 있다. 예를 들어 Three.js 로더의 `gltf.parser.associations.get(object)?.nodes`를 원본 이름과 대조한다. 여러 primitive로 구성된 메시의 표정은 상위 glTF 노드가 공유하므로 하나의 트랙만 만든다.
3. 아래는 Node.js에서 한 클립을 쓰는 예다. 스킬에서 모듈을 복사한 뒤 호출한다. `frames` 각 행은 실제 샘플에서 읽은 `handQuaternion`과 `weights` 배열이다. `handNode`, `faceNode`에 작업 파일의 노드 번호를 준다.

```js
import {readFileSync, writeFileSync} from "node:fs";
import {withPoseClips} from "./pose-clips.mjs";

function saveExample(frames, handNode, faceNode) {
  const clips = [{
    name: "Wave", fps: 30, tracks: [
      {node: handNode, path: "rotation", samples: frames.map(f => f.handQuaternion)},
      {node: faceNode, path: "weights", samples: frames.map(f => f.weights)}
    ]
  }];
  const example = withPoseClips(readFileSync("avatar.glb"), clips);
  writeFileSync("example.glb", example, {flag: "wx"});
}
```

- 각 표본은 부모 기준 **최종 로컬값**이다. `translation`과 `scale`은 XYZ, `rotation`은 단위 쿼터니언 XYZW이다. 이전 표본과 반구가 다르면 부호를 정리한다. `weights`에는 해당 메시의 모프 순서대로 전체 배열을 넣는다. 각 클립은 모든 트랙의 표본 수가 같아야 한다. LINEAR 보간을 쓴다. 전환이 갑작스러운 스위치는 별도 클립으로 나누거나 이동 경로를 만든다.
- JSON과 내장 BIN 한 개, 비어 있는 애니메이션 목록, 로컬 TRS 노드를 전제로 한다. 원래 버퍼와 인덱스를 유지하고 뒤에 애니메이션 데이터를 붙인다. 이미 애니메이션이나 외부 파일이 있는 자산, 행렬로만 표현한 대상 노드는 먼저 별도 사본에서 정리한다. 셰이더, 런타임의 버텍스 색 갱신, 가닥별 시뮬레이션은 이 키로 전달되지 않는다.
- 저장본을 다시 연다. 원래 입력 제어기를 끄고 표준 플레이어에서 클립마다 첫 동작, 손목의 각도 전환, 눈 감김 중간, 복귀와 마지막 프레임을 확인한다. 모든 트랙의 값과 화면을 대조하고 기존 모델 데이터가 보존됐는지도 검사한다. 같은 클립을 순환 재생할 때는 처음과 끝의 위치·각도와 속도를 확인한다.

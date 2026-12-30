# 머리와 옷이 뒤따르는 움직임

[English](secondary.en.md) · [한국어 작업 순서](../SKILL.md)

시트나 요청에 따라 관성과 길이를 표현할 부위를 정한다. 작은 귀걸이, 딱딱한 금속판, 묶인 머리 뿌리와 긴 옷자락은 회전축과 움직임이 다르다. 먼저 무게 중심, 고정점, 실제 이동 가능한 공간을 사선과 옆면에서 확인한다. 회전을 꺼도 자연스러워야 한다.

## 짧은 머리 다발과 옷자락의 제한된 회전

[기본 회전 분담](studio.md)을 확인한 뒤 사용한다. [spring_nodes.py](../scripts/spring_nodes.py)는 연속적인 XYZ 오일러 입력에 반응하는 감쇠 진동을 Blender 4.5 Geometry Nodes 시뮬레이션으로 계산한다. 응답 종류마다 정점 하나로 지연 각도를 읽어 여러 보조 뼈로 나누어 보낸다. 재생에 Python 자동 실행이 필요 없다. 접촉을 스스로 해결하는 솔버나 천의 신장·굽힘을 푸는 시뮬레이션은 아니다.

1. 인물의 회전을 전달하는 본 아래에 선택 부위 전용 뼈를 만든다. 뿌리는 덜 움직이고 중간부터 회전이 늘도록 가중치를 붙인다. 머리카락 다발, 해당 다발에 그린 윤광, 가닥과 윤곽선도 같은 회전을 받는지 확인한다. 이미 머리나 옷 물리가 적용되어 있다면 한쪽만 작동시킨다.
2. 한 묶음에 실제 고정점을 둔다. `response_matrix`는 정지 상태의 아마추어 축에서 정의한 작은 회전 이득을 로컬 뼈 축으로 바꾼다. 입력 각도마다 세 축을 섞으려면 3×3 행렬을 전달한다. 아래 값은 짧은 다발 하나의 시험 예다. 캐릭터 크기, 끝점까지의 길이와 실제 근접면에 맞춰 다시 정한다.

```python
import bpy
import spring_nodes as sn

# rig는 아마추어, turn은 XYZ 오일러 입력용 오브젝트다.
panel = bpy.data.objects.new("Secondary", None)
collection = bpy.context.collection
collection.objects.link(panel)
gain = sn.response_matrix(rig, "Wisp", [.12, .15, .08])
spec = {
    "responses": {"hair": {"hz": 3.2, "damping": .57}},
    "targets": {"Wisp": {"response": "hair", "strength": "Hair",
                         "limits": [2.5, 2., 2.], "matrix": gain}},
}
signals = sn.install(rig, turn, panel, spec, collection=collection)
```

3. 오브젝트 모드, 제약 없는 중립 보조 뼈, 서로 다른 세 오브젝트를 사용한다. `turn.rotation_euler`의 로컬 입력은 라디안, `limits`는 로컬 축별 최대 각도(도)다. `hz`는 고유진동수, `damping`은 0 초과 1 미만의 감쇠비다. `panel["Hair"]`는 0에서 1까지다. 0이면 일반 FK만 남는다. 센서 컬렉션은 뷰 레이어에 두고 이동·숨김·GLB 출력에서 주의한다. 센서와 읽기용 Empty는 스킨 대상에서 뺀다.
4. 의상 안감, 귀, 렌즈, 손과의 최소 여유를 먼저 잰다. 길이 100mm인 끝을 한 축으로 3° 돌리면 약 5.2mm 움직인다. 여러 뼈의 회전이 누적되고 가닥이 더 돌출될 수 있다. 필요하면 고정점을 옮기고 축별 회전 한도와 이득을 줄인다. 긴 머리가 어깨를 타거나 천이 팔 위로 미끄러져야 한다면 접촉 제약, 보정 키나 충돌체를 쓰는 별도 방식으로 해결한다.

## 특정 방향에서만 끝이 파고들 때

같은 입력으로 관성 강도를 0과 1로 바꿔 본다. 정지 상태에서도 닿는다면 고정점·깃 안쪽·머리 끝의 위치부터 고친다. 기울일 때만 파고들면 그쪽 다발의 가중치와 안감 안쪽이 목을 따라가는 비율을 먼저 본다. 다음으로는 실제 겹치는 각도에서 필요한 최소 이동을 측정한다. 뿌리가 속에 숨은 다발이나 이동 가능한 소품에 아래 보정을 쓸 수 있다.

```python
# 장면이 미터 단위일 때만 0.004가 4mm다. 로컬 이동 채널을 비워 둔다.
guard = sn.clearance_offset(rig, "Wisp", (0., 0., .004),
                            [(-1.6, 1.7, -.04), (.55, 1.5, 0.)])
sn.install_clearance(rig, turn, "Wisp", guard)
```

- `delta`는 중립 아마추어 좌표에서 측정한 최대 이동 벡터다. 각 행은 XYZ 입력 **라디안**에 각각 곱할 계수다. 각 행의 내적 중 가장 큰 값을 0~1로 제한해 이동량으로 쓴다. 반대편 계수는 그쪽 접촉을 다시 보고 정한다. 대상은 위치를 로컬로 조절할 수 있고 부모 끝에 연결되지 않은 전용 뼈다. 액션과 NLA를 만들기 전에 한 번만 적용한다.
- 이 보정은 측정한 포즈에 맞춘다. 계산 중 주변 형상을 읽지 않는다. 관성 진폭과 구분해 시험한다. 뿌리의 들뜸, 안감의 뒤집힘, 다발의 흔들림이 남아 있는지 확인한다. 고정된 뿌리가 보일 때는 중간 뼈 아래의 가중치만 바꾼다.
- 시험용 회전 조합에 양방향 대각선, 방향 전환 직후, 중립 복귀와 감속 구간을 넣는다. 중앙 앞머리와 안경 코받침, 귀 앞 잔가닥과 안경다리, 목덜미와 후드 안쪽은 각각 검사한다. 관성 중간값에서 검출한 프레임을 다음 판에도 포함한다.

## 재생 시험

제어 방식이 다른 리그의 타이밍은 [공통 입력을 재생하고 비교 영상으로 만들기](review.md#take)를 사용한다. 정지 포즈 단계를 하나씩 렌더하는 것과 연속 프레임 시험을 구분한다.

- 장면을 저장해 스크립트 자동 실행을 끄고 다시 연다. 입력이 정지한 프레임부터 **한 프레임씩 앞으로** 재생한다. 시작 프레임에서 초기화하고 양쪽 회전, 멈춤, 반전, 중립 복귀 후 충분한 정지 구간을 둔다. 시간을 건너뛰는 정지 포즈 검사만으로 관성 반응을 판정하지 않는다.
- `Oscillator(**row).step(angles, seconds)`로 기준 지연을 계산해 센서의 월드 위치와 비교할 수 있다. 각 뼈에 `angles_for(target, lag, strength)`를 적용해 로컬 회전과 비교한다. 임의 시점 렌더가 필요하면 네이티브 시뮬레이션 캐시를 별도 사본에 굽거나 매번 시작 프레임부터 진행한다.
- 바깥쪽 끝의 최대 변위, 진동이 잦아들기까지 시간, 좌우 차이와 머리를 멈춘 뒤의 접촉을 확인한다. 기본 자세, 최대 동작, 바뀌는 방향을 포함해 실제 메시와 가닥을 검사한다. 깃과 앞머리가 관통하면 정적 기준부터 다시 본다. [접촉 도구](review.md)는 검사 대상에서 표시용 윤곽선만 뺀다.

## 가닥 끝이 한꺼번에 흔들릴 때

모발 묶음을 제어하는 뼈가 움직여도 각 가닥의 끝 선이 통째로 따라가면 [strand_flex.py](../scripts/strand_flex.py)로 추가 휨을 줄 수 있다. 열린 Blender Hair Curves용이다. 동일한 묶음에 속한 여러 오브젝트가 하나의 노드 그룹을 공유할 수 있다. 각 가닥은 고유한 제어점과 0~1 응답 계수를 갖는다.

```python
import numpy as np
from strand_flex import flex_group, attach
panel["Fibre"] = 1.
panel.id_properties_ui("Fibre").update(min=0., max=1., default=1.)
tree = flex_group()
factors = np.random.default_rng(7).uniform(.25, 1., len(full.data.curves))
attach(full, tree, signals["quick"], factors, gain=.14, limit=1.3,
       control=(panel, "Fibre"))
# 미리보기용 머리카락이 원본에서 매 6번째 가닥만 고른 경우
attach(preview, tree, signals["quick"], factors[::6], gain=.14, limit=1.3,
       control=(panel, "Fibre"))
```

- `signals`는 위의 `install`이 돌려준 응답별 신호다. 실제 설정에 들어간 이름을 쓴다. 신호의 월드 위치가 가닥의 중립 로컬 축에 대응하는 라디안이어야 한다. 회전축이 다른 형상은 중립에서 축을 정렬하거나 신호를 변환한다.
- 각 제어점까지의 구간을 돌리고 가닥마다 변위를 누적한다. 뿌리와 제어 다각형의 마디 길이를 유지한다. 보간 후 곡선의 길이까지 완전히 보존되지는 않는다. `gain`은 입력에 대한 반응, `limit`은 최대 휨 각도(도), `control`은 전체 가중치다. 계수 0이면 묶음의 기본 움직임만 남는다.
- 신호가 큰 순간과 방향이 바뀐 직후에 머리 끝을 측정한다. 원본·미리보기의 같은 가닥, 머리핀·안경과 가까운 가닥을 각각 확인한다. 충돌을 스스로 피하는 시뮬레이션은 아니다. [가닥과 장식의 교차](review.md)를 검사하고 영역별 휨·여유 공간을 수정한다.
- GLB는 이 노드를 실행하지 않는다. 묶음 뼈로 근사한 결과와 가닥별 결과가 어느 각도에서 다른지 검수한다.

## 브라우저에서 같은 동작을 쓰는 경우

GLB 자체는 Blender 시뮬레이션을 실행하지 않는다. 앱이 별도 코드를 허용하면 같은 `spec`을 JSON으로 저장하고 [spring-player.mjs](../assets/spring-player.mjs)를 앱 모듈에 복사한다. 뼈의 로컬 축과 부모가 그대로 수출됐는지 먼저 확인한다. 앱에서 뼈 이름을 바꿨다면 원래 이름과 대응표를 만든다. 정적 뷰어에는 중립 모델이 열린다.

```js
import {SpringBank} from './spring-player.mjs';
const follow = new SpringBank(spec);

function afterPose(angles, seconds, levels) {
  // 주 동작과 FK를 매 프레임 다시 적용한 직후 호출한다.
  const local = follow.step(angles, seconds, levels);
  for (const [key, xyz] of Object.entries(local)) {
    const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(...xyz, 'ZYX'));
    bones.get(key).quaternion.multiply(q);
  }
}
```

`angles`는 같은 컨트롤의 연속적인 XYZ 라디안 배열이다. `seconds`는 직전 갱신부터 경과한 초, `levels`는 예를 들어 `{Hair: 0.7}`이다. 정지 후에도 `follow.active` 동안 갱신한다. 첫 입력, 추적 재연결과 탐색 직후에는 0초를 보낸다. 직전 결과에 반복해서 곱하면 자세가 떠다닌다. 카메라 축 변환과 본의 로컬 회전을 혼동하지 않는다. 동일한 각도·시간으로 실제 내보낸 파일과 편집본의 결과를 표본마다 대조한다.

위치 보정을 쓴 뼈는 `guard`도 함께 보관한다. 웹에서 같은 모듈의 `clearanceOffset(guard, angles)`가 로컬 이동 벡터를 반환한다. Three.js에서 부모 기준 위치에 더할 때는 정지 쿼터니언을 먼저 적용한다. 뼈 축과 단위를 유지한 GLB의 예다.

```js
import {clearanceOffset} from './spring-player.mjs';
// 매 프레임 restPosition, restQuaternion의 원래 값을 사용한다.
const v = new THREE.Vector3(...clearanceOffset(guard, angles));
bone.position.copy(restPosition).add(v.applyQuaternion(restQuaternion));
```

## 다리나 팔을 접을 때 지나가는 공간

서 있는 자세에 맞춘 장식이 움직이는 다리의 경로와 겹칠 수 있다. 시트의 뒷모습으로 깊이를 먼저 맞춘다. 자세를 펴도 닿는다면 먼저 고정 위치나 곡률을 고친다. 평소에는 충분히 떨어져 있고 무릎을 깊게 접을 때만 문제가 생기면 관절 각도에 따라 장식이 비켜 가는 회전을 쓸 수 있다.

1. [포즈 검사](review.md#sweep)로 허벅지가 앞, 수직, 뒤에 있을 때 무릎만 움직여 본다. 양발의 부츠·바짓단과 등 쪽 겉옷을 함께 검사한다. 팔에도 같은 방법을 쓴다.
2. 몇 개의 회전 중심에서 움직이는 양을 바꾸며 검사한다. 회전을 더 주면 부츠를 피하면서 등 쪽 천을 뚫을 수 있다. 회전의 하한과 상한 사이에 여유가 남는 중심을 찾는다.
3. [spring_nodes.py](../scripts/spring_nodes.py)의 `swing_rule`에 회전축, 최대 각도, 반응 구간과 참조할 각도를 넣는다. 빈 장면에서 생성한 새 리그의 중립 상태에 `install_swing`을 한 번 적용한다. 기존 관절을 덮어쓰기 전에 제약의 순서와 축을 확인한다.

```python
from spring_nodes import swing_rule, install_swing

# 이 예시의 무릎은 접히면 로컬 X 음수, 허벅지는 앞으로 들면 양수다.
rule = swing_rule(rig, "Ribbon.03", (1., 0., 0.), 37., (35., 108.), [
    [("Shin.L","X",-1.), ("Thigh.L","X",-0.8)],
    [("Shin.R","X",-1.), ("Thigh.R","X",-0.8)],
])
helper = install_swing(rig, rule)
```

- 파이썬 인자는 아마추어 정지 공간의 축과 도 단위다. 각 행은 포즈 본의 로컬 XYZ 회전 성분에 계수를 곱해 더한다. 가장 큰 행으로 반응 구간을 읽고 양 끝에서 완만하게 가감한다. 자동 충돌 해법이 아니므로 각도와 계수를 시트 및 리그에서 다시 정한다. 회전이 ±180°를 넘어가거나 XYZ 각도 분해가 불안정하면 연속적인 다른 조작값을 쓴다.
- 보조 오브젝트와 Copy Rotation 제약은 기본 GLB에 저장되지 않는다. `rule`을 JSON으로 보관하면 [spring-player.mjs](../assets/spring-player.mjs)의 `swingAngle`이 같은 규칙을 계산한다. 리그의 로컬 축이 유지된 경우의 예다. `local`은 각 관절의 로컬 XYZ 라디안 배열을 담은 객체다. 누락된 값은 중립이다.

```js
import {swingAngle} from "./spring-player.mjs";
const angle = swingAngle(rule, local);
const axis = new THREE.Vector3(...rule.axis).normalize();
const correction = new THREE.Quaternion().setFromAxisAngle(axis, angle);
bone.quaternion.copy(rest).multiply(correction).multiply(manual).multiply(spring);
```

- 정지 자세에서 처음 움직이는 시점, 반응 중간, 최대, 양쪽을 바꾸는 순간과 복귀를 다시 연 Blender와 실제 로더에서 확인한다. 안쪽으로 접힌 뼈의 두께, 장식 자체가 겹치는지, 다른 소품과 겉옷의 경로를 함께 본다. 대상 앱에서 이 제어를 실행할 수 없으면 [동작 예제 GLB로 저장](exchange.md#clips)하거나 지원 범위를 밝힌다.

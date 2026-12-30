# 같은 카메라로 수정 전후 확인하기

[English](review.en.md) · [한국어 작업 순서](../SKILL.md)

도구는 선택 사항이다. 셸에서 스킬을 설치한 폴더의 `scripts` 경로와 작업 폴더를 구별한다. 아래는 작업 폴더에서 실행하는 PowerShell 예시다. Blender 4.5의 백그라운드 실행과 별도의 Python 3.10 이상을 기준으로 한다. 추가 Python 패키지는 필요 없다.

## 1. 구도 고정

```powershell
$homeDir = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$tools = Join-Path $homeDir 'skills/avatar-studio/scripts'
$blender = 'blender'
$review = Join-Path $tools 'render_views.py'

& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P $review -- v01.blend --out review/v01 --mode scene
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P $review -- v02.blend --out review/v02 --mode scene --match review/v01/views.json
```

Blender가 PATH에 없다면 `$blender`에 설치된 실행 파일 경로를 넣는다. 파일을 직접 연 Blender 세션에서는 실행하지 않는다. [렌더 도구](../scripts/render_views.py)는 새 프로세스에서 지정한 편집본을 열거나 파일 내부에 리소스를 포함한 GLB를 가져온다. 실행 중에만 장면 설정을 바꾸고 원본을 저장하지 않는다. 출력 폴더는 매번 새로 선택한다.

| 선택 사항 | 사용 방법 |
| --- | --- |
| 기본 카메라 | 전신 정면, ±45°, ±90°, 후면. +90°는 +X에서 보는 시점이다. `--yaw 0 45 -45 65 -65 90 -90 135 180`처럼 지정할 수 있다. |
| 얼굴 구도 | 예를 들어 `--center 0 0 1.42 --height 0.38 --size 900 900 --pitch 8`로 중심·세로 범위·가로 세로 픽셀·위쪽 각도를 준다. 수치는 모델에서 다시 잰다. |
| 초점 유지 | 첫 장면의 `views.json`을 `--match`에 준다. 자동 구도는 꼬리·바닥·숨기지 않은 배경에 따라 달라진다. 얼굴은 두상 중심을 직접 지정한다. |
| 조명과 재질 | `--mode scene`은 장면 조명과 재질, `studio`는 통일된 조명, `clay`는 무채색을 쓴다. 검수는 Cycles CPU 정투영으로 하며 원래 장면의 합성과 카메라 효과는 제외한다. 최종 색은 대상 앱에서도 본다. |
| 가림 | `--hide 'Hair*' --hide 'Glasses'`처럼 실제 오브젝트나 컬렉션 이름을 쓴다. 형태를 볼 때와 다시 모두 켠 때를 비교한다. |
| 표정과 자세 | `--frame 12`, `--prop 'Face_Control:Blink.L=0.75'`, `--shape 'blinkLeft=1'`처럼 파일에 실제로 있는 값만 쓴다. 컨트롤 드라이버와 키를 중복 구동하지 않는다. |
| 단독 보기 | `--only 'Hand.L' --only 'Nails.L'`처럼 오브젝트나 컬렉션을 지정한다. 조명·리그는 유지한다. 원래 렌더에서 숨겨 둔 것은 다시 켜지지 않는다. [손 전용 카메라](hands.md)도 사용한다. |
| 회전 | `--rotate 'Turn=12,-8,35'` 또는 `--rotate 'Rig:Head=0,0,12'`로 해당 오브젝트나 포즈 본에 로컬 XYZ 각도를 도 단위로 덮어쓴다. 리그의 로컬 축을 먼저 확인한다. |
| 교차 후보 | `--check 'Hand.L' 'Hand.L' --check 'Forearm.L' 'Sleeve.L'`처럼 정확한 메시 이름 두 개를 준다. 반복해서 다른 쌍을 지정할 수 있다. |
| 품질 | 기본 4샘플은 구도 검사용이다. 눈가·가는 머리카락의 노이즈를 구분할 때는 `--samples 16` 등으로 올려 비교한다. |

`--match`는 카메라만 복원한다. 포즈·가림·조명·샘플은 따로 맞춘다. 드라이버나 애니메이션이 지정한 값을 덮어쓸 수 있다. 결과 PNG를 직접 열어 변화를 확인한다. 자동 실행을 끈 상태에서 외부 애드온이나 스크립트가 필요하면 지원하지 못한 동작을 기록한다.

[mesh_audit.py](../scripts/mesh_audit.py)는 뷰 레이어에서 현재 평가한 메시를 월드 좌표로 검사한다. `views.json`의 `contacts`에 겹치는 면 쌍, 주변의 주된 정점 그룹, 평가된 면 번호 예시가 들어간다. 원본 메시와 평가된 면 번호는 다를 수 있다. 경고가 있으면 해당 부위의 앞·옆·뒤를 확인한다. 맞닿음이나 의도적인 겹침도 잡힐 수 있다. 완전한 내부 포함, 공유 정점끼리의 접힘, 렌더 전용 세분화 차이는 놓칠 수 있다.

<a id="sweep"></a>

## 포즈 경로와 접점 검사

정지 화면만으로 판단하기 힘든 구간은 [pose_sweep.py](../scripts/pose_sweep.py)로 검사한다. 별도 작업 파일에서 중립과 복귀, 주먹 중간, 들고 있는 소품, 양쪽으로 기울인 목을 실행한 예다. 아래 이름을 실제 장면에 맞게 바꿔 `path.json`으로 저장한다.

```json
{
  "rig": "Body",
  "pairs": [
    ["Palm.?", "$self"],
    ["Palm.L", "Handle"],
    ["@Forelocks*", "Lens"],
    ["Sleeve.?", "Cape"]
  ],
  "gaps": [
    {"name":"index", "a":"Palm.L", "source":["Index.03.L"], "target":["Hand.L"]},
    {"name":"prop", "a":"Handle", "b":"Palm.L", "target":["Thumb.03.L"]}
  ],
  "cases": [
    {"name":"grip", "intervals":12, "prop":{"Gesture:Grip.L":1}},
    {"name":"return", "intervals":8},
    {"name":"carry", "prop":{"Gesture:Carry":1}},
    {"name":"left", "intervals":4, "prop":{"Gesture:Carry":1}, "rotate":{"Look":[12,8,-30]}},
    {"name":"right", "intervals":8, "prop":{"Gesture:Carry":1}, "rotate":{"Look":[-9,4,30]}}
  ]
}
```

```powershell
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$tools/pose_sweep.py" -- actor.blend path.json --out review/path.json
```

- `intervals`는 직전 목표에서 이번 목표까지 입력값을 나눈 구간 수다. 생략하면 끝점만 본다. `prop`은 오브젝트의 사용자 속성, `rotate`는 오브젝트 또는 `리그:본`의 로컬 XYZ 각도(도), `shape`는 해당 이름의 모든 표정 키를 뜻한다. 각 목표에 빠진 값은 파일을 열었을 때의 값으로 돌아온다. 정수·스위치는 각 구간 마지막에 변한다. 드라이버로 제어하는 값은 그 입력을 움직인다. 제약과 드라이버는 매번 Blender가 다시 평가한다.
- `pairs`의 각 항목은 메시 이름 패턴 두 개다. `@`는 컬렉션, 오른쪽의 `"$self"`는 왼쪽 메시마다 자신의 다른 면과 검사한다. 실제로 교차를 허용하지 않는 쌍만 모아 `--fail-on-contact`를 쓴다. 수가 많을 때는 연관된 신체 부위끼리 묶는다. `world_bounds`는 해당 면들이 겹칠 수 있는 월드 범위다. 깊이나 부피를 뜻하지 않는다.
- `gaps`는 정확한 메시 이름 A의 정점에서 B의 면까지 샘플링한다. `source`와 `target`은 지배 가중치 기준의 정점 그룹 이름 목록이다. 한 물체 안이면 양쪽 모두 필요하다. `distance`의 단위는 월드 좌표다. 방향을 바꾸면 최솟값이 달라질 수 있다. 예상보다 작은 값은 `start`와 `end`를 확인하고 해당 부위의 `pairs`도 같이 검사한다.
- [가닥과 장비 접점](groom.md)의 예는 `"fibres":[["Fine.*","Frame*"]], "fibre_gap":{"clearance":0,"tolerance":0.00002,"catmull":true}`다. 가닥은 뷰 레이어에 보여야 한다. 지정한 여유 안에 들어오거나 판정이 불확실한 구간도 `fibre_hits`에 보고한다. 일반 메시로 옮긴 잔머리는 `pairs`에 별도로 넣는다. 관성은 [시간 순서대로](secondary.md) 표본을 다시 평가한다.
- 팔을 올리면서 손을 쥐는 동작이라면 해당 케이스에 `"moves":["UpperArm.L","Forearm.L","Index.01.L"]`처럼 변해야 하는 뼈를 적는다. `rig`와 실제 뼈 이름이 필요하다. 마지막 표본의 부모 기준 행렬을 로드 직후와 비교한다. 최댓값이 0.00001 이하면 `no_motion`에 기록하고 명령이 실패한다. 부모를 따라 이동한 것만으로는 통과하지 않는다. 관절의 방향과 각도가 의도에 맞는지는 렌더와 실제 수치로 따로 본다.
- `rig`를 지정하면 처음과 복귀 시 모든 뼈의 월드 행렬 성분 차이 중 최댓값을 기록한다. `"record_matrices": true`는 각 표본도 기록한다. 행렬과 표정 키가 원래대로 돌아왔는지, 무효 드라이버 및 외부 이미지 목록에 문제가 없는지 본다. 합계가 0이어도 프레임 사이의 관통이나 외모까지 보증되지는 않는다.
- [toon.outline](../scripts/toon.py)이 명시적으로 표시한 외곽선은 접촉과 무채색 렌더에서 잠시 제외한다. `--include-ink`로 포함하고, 예전 외곽선은 이름을 확인한 뒤에만 `--omit-shell 'Stroke'`로 지정한다. 경로 계획은 `include_ink`, `omit_shell` 배열을 쓴다. 제외된 목록을 확인한다. 안감이나 천의 실제 두께는 그대로 둔다. 윤곽선이 포함된 원래 재질 렌더도 본다.

### GLB에서만 생긴 교차 후보

재질, UV, 법선이 갈리는 정점은 GLB에서 같은 위치에 다른 번호로 저장될 수 있다. 자기 교차 검사의 `pairs`는 후보 총수이고 `coincident_corner_pairs`는 그중 **서로 다른 정점의 XYZ가 정확히 일치하는 모서리 점**을 가진 쌍이다. 나머지 예시는 `other_examples`에 따로 남긴다. 손끝끼리 실제로 닿아도 같은 좌표가 될 수 있어 자동으로 제외하지 않는다.

원본은 그대로 두고 표시용 선을 분리한다. 의심되는 손톱이나 재질 경계를 확대하고, 위치를 합친 별도 시험 사본의 결과와 비교한다. [실제 로더](exchange.md)의 표면에 `Sample.topology()`를 쓰면 원래 번호와 같은 좌표를 묶은 상태의 열린 모서리·세 면 이상 만나는 모서리 수를 따로 본다. 여러 겹 옷감이나 서로 닿는 손가락을 일괄 병합하지 않는다.

### 같은 자세 목록을 렌더로 확인하기

`render_views.py --poses`에 포즈 검사의 JSON을 주면 **cases에 적힌 경로만** 같은 카메라로 렌더한다. 예시는 눈 감기 4단계와 복귀다. 실제 이름에 맞춘다.

```json
{
  "cases": [
    {"name": "open"},
    {"name": "blink", "prop": {"Face:Close": 1}, "intervals": 4},
    {"name": "release"}
  ]
}
```

```powershell
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P $review -- v02.blend --out review/eyes --poses checks/blink.json --yaw 0 45 -45 --center 0 0 1.42 --height .24 --size 720 512
```

- 시작·복귀 장면도 목록에 넣는다. 누락한 채널은 매번 처음 값이 목표다. 정수와 스위치는 각 구간의 마지막에만 바뀐다. `--frame`을 지정해도 자세마다 타임라인이 흐르지 않는다. 관성은 [연속 재생](secondary.md)으로 따로 본다.
- `series.json`에 각 단계의 입력이 담긴다. `000`, `001` 등 시간 순서 폴더마다 `views.json`과 각도별 PNG가 들어간다. 새 파일을 다시 열어 과거판의 첫 장을 `--match review/eyes/000/views.json`에 주면 같은 경로를 다시 그릴 수 있다.
- `moves`, 접촉과 복귀 오차는 `pose_sweep.py`에서 판정한다. 목록을 재생한 것만으로 관절이 실제로 움직였다고 보지 않는다. GLB에서는 지원하는 모프와 관절로 변환하고 실제 로더에서 같은 순서를 검사한다.

### 연결부와 다른 관통을 분리하기

꼬리가 옷을 통과해 고정되는 경우처럼 시작부터 겹치는 부분이 있어도 두 물체 전체를 검사에서 빼지 않는다. 우선 중립에서 원래 교차하는 면과 위치를 확인한다. 팔을 높이 올린 채 손을 펴거나, 허벅지를 수직으로 두고 무릎만 깊게 접었다가 다리를 뒤로 보낼 때도 확인한다. 걷기 한 자세만으로는 부츠와 긴 장식이 닿는 순간을 놓치기 쉽다.

```json
{
  "rig": "Body",
  "pairs": [["Cord","Coat"], ["Cord","Boot.?"], ["Cord","$self"]],
  "attachments": [
    {"a":"Cord","b":"Coat","center":[0,0.08,0.87],"radius":0.025}
  ],
  "cases":[
    {"name":"bend","intervals":12,"rotate":{"Body:LowerLeg.L":[-90,0,0]},"moves":["LowerLeg.L"]},
    {"name":"back","intervals":6,"rotate":{"Body:UpperLeg.L":[-10,0,0],"Body:LowerLeg.L":[-85,0,0]}},
    {"name":"return","intervals":10}
  ]
}
```

- `center`와 `radius`는 파일을 처음 연 상태의 월드 좌표와 거리다. 선택한 두 메시 이름은 `pairs`에 포함되어야 한다. 각 면을 구성하는 모든 점이 같은 구 안에 있고 두 물체 사이에 실제 교차가 있어야 한다. 면 번호를 추적하므로 중간에 토폴로지가 달라지는 메시에는 쓰지 않는다.
- `pairs` 합계에는 연결부도 남는다. `outside_attachment`는 지정한 영역 밖의 교차 수다. `outside_examples`로 문제 면을 찾는다. `--fail-on-contact`는 연결부를 포함한 모든 교차에서 실패한다. `--fail-outside-attachments`는 지정한 연결 밖의 교차와 모발 접촉에서 실패한다. 구 안에서 일어난 새 관통은 따로 구별하지 못한다. 영역을 필요한 만큼만 잡고 실제 그림을 확인한다.

<a id="take"></a>

## 두 리그에 같은 동작을 넣어 비교 영상 만들기

두 리그의 컨트롤 이름이 달라도 **입력의 의미와 타이밍**을 맞출 수 있다. [motion_take.py](../scripts/motion_take.py)는 별도 Blender 프로세스에서 첫 프레임부터 빠짐없이 순서대로 진행한다. [motion_pair.py](../scripts/motion_pair.py)는 두 결과의 카메라와 시간, 요청한 입력을 대조한 뒤 두 영상을 나란히 놓는다. 독립 제작 조건이 있다면 비교 대상은 독립본을 고정한 다음에만 연다.

1. 작업 폴더에 공통 입력 `track.json`을 만든다. 예시는 고개를 돌리고, 눈을 감았다 뜨고, 반대쪽으로 돌았다가 중립에서 멈춘다. 구도와 각도 범위를 캐릭터에 맞춘다. 단위와 몸의 정면, 로컬 축, 양수 방향이 서로 다른 리그를 먼저 정렬한다.

```json
{
  "fps": 30,
  "camera": {"size":[720,768], "center":[0,0,1.35], "height":0.72, "pitch":0, "yaw":[0]},
  "curve": "smooth",
  "keys": [
    {"frame":1,  "values":{"turn":[0,0,0],    "blink":0}},
    {"frame":15, "values":{"turn":[10,-5,35], "blink":0}},
    {"frame":18, "values":{"turn":[10,-5,35], "blink":1}},
    {"frame":22, "values":{"turn":[10,-5,35], "blink":0}},
    {"frame":40, "values":{"turn":[-8,4,-30], "blink":0}},
    {"frame":54, "values":{"turn":[0,0,0],    "blink":0}},
    {"frame":80, "values":{"turn":[0,0,0],    "blink":0}}
  ]
}
```

2. 아래처럼 리그마다 `a.json`, `b.json`을 준비한다. 대상 이름만 바꾸고 양쪽 입력의 의미가 같은지 확인한다. 같은 속성을 두 번 제어할 수 없다.

```json
{
  "channels": {"turn":["Turn"], "blink":["Face:Close.L","Face:Close.R"]},
  "hold": {"Secondary:Hair":1},
  "watch": ["Body:Neck","Body:Wisp"]
}
```

- 길이 3 배열은 **XYZ 오일러 모드 오브젝트**의 로컬 각도(도), 숫자는 오브젝트의 실수형 사용자 속성이다. 모든 키에 모든 채널을 적는다. 음소, 좌우 눈, 팔 올림을 독립 채널로 추가할 수 있다. 프레임은 1부터 증가하고 fps는 1~240의 정수다. 키 사이는 기본 선형이다. `smooth`는 각 구간 양끝에서 속도가 0이 된다. 추적값을 그대로 재현할 때는 매 프레임 한 줄을 준다.
- `hold`는 재생 내내 유지할 값이다. 원래 값도 기록한다. `watch`에 넣은 뼈는 부모 기준 행렬을 매 프레임 첫 장과 비교한다. 전체 구간에서 변화가 없는 뼈는 보고하고 실패한다. 두 항목은 생략할 수 있다. 필요한 관절을 지정해야 입력만 움직이는 오류를 찾을 수 있다.
- 소스에 액션을 연결하지 않은 중립 편집본을 사용한다. 대상에 액션·NLA 트랙이 있거나 입력 자체를 드라이버가 덮어쓰면 멈춘다. 시간 재매핑이나 카메라 전환도 사용하지 않는다. 고정 카메라는 한 번에 한 방향이다.

3. 먼저 `--check-only`로 컨트롤과 뼈를 확인한다. `--frames 1 15 18 40 80`을 대신 붙이면 전 구간을 진행하며 지정한 프레임만 렌더한다. 두 옵션 모두 영상용 출력과는 다른 폴더에 저장한다. 아래 명령으로 전체를 렌더한다. `$tools`와 `$blender`는 이 문서 시작 부분에서 정한 값이다.

```powershell
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$tools/motion_take.py" -- a.blend track.json a.json --samples 16 --out review/take-a
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$tools/motion_take.py" -- b.blend track.json b.json --samples 16 --out review/take-b
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$tools/motion_pair.py" -- review/take-a/take.json review/take-b/take.json --labels "A" "B" --out review/motion.mp4
```

4. `take.json`에 실제 적용 오차, 관절 움직임과 입력값이 담긴다. 출력은 1920×1080 무음 H.264 영상이다. 한글 제목을 쓰려면 `--font`로 해당 글꼴 파일을 지정한다. 도구는 카메라 정보, 프레임별 입력, fps와 PNG 크기가 같고 모든 프레임이 있는지 확인한다. 같은 폴더 안에 각 프레임당 한 PNG가 있어야 한다. 다른 렌더러도 동일한 `fps`, `camera`와 각 행의 `frame`, `values`, `file`이 들어간 `rows`를 쓸 수 있다. 파일명에 경로를 넣지 않는다.

입력이 같아도 실제 관절의 축, 감쇠와 시선, 제어에 대한 반응은 다를 수 있다. 영상을 열어서 양끝·방향 전환·멈춘 뒤를 느리게 보고 눈꺼풀, 머리카락 끝, 목과 옷의 차이를 기록한다. 메타데이터만으로 외모나 광원, 시뮬레이션 캐시의 일치까지 판단하지 않는다.

## 2. 시트와 두 버전 겹치기

[비교 도구](../scripts/compare_views.py)는 두 렌더 폴더의 구도가 다르면 중단한다. 결과는 원본과 렌더를 상대 경로로 읽는 로컬 HTML이다. 브라우저에서 원화와 수정 전 사이를 전환하고, 슬라이더로 수정 후의 비중을 바꾼다. 그림을 눌러 세 칸의 같은 부분을 확대한다. 화살표 키로 각도를 이동한다.

```powershell
python "$tools/compare_views.py" review/v01 review/v02 --labels "채택본" "시험본" --out review/changes.html
python "$tools/compare_views.py" review/v01 review/v02 --refs alignment.json --out review/with-art.html
```

서로 다른 키와 단위를 가진 파일은 실제 단위 그대로 비교할지, 전신 두 기준점으로 한 번만 정렬할지 먼저 정한다. 구도가 다른 두 결과를 같은 카메라라고 기록하지 않는다. 손 전용 검수끼리는 같은 좌우·배율·중심과 해상도를 지정한다.

원화가 있을 때만 다음과 같이 `alignment.json`을 작업 폴더에 만든다. 키는 카메라 각도이고 그림의 경로는 JSON 파일을 기준으로 한다. `source`와 `render`에는 각각 **중심선 X, 위쪽 기준 Y, 아래쪽 기준 Y**를 픽셀로 쓴다. 좌상단이 원점이다.

```json
{
  "0":  {"image":"sheets/outfit.png", "source":[340,90,1290], "render":[360,50,850]},
  "90": {"image":"sheets/outfit.png", "source":[920,90,1290], "render":[350,50,850]}
}
```

예시에서는 원화의 정수리부터 발바닥까지가 1,200px, 첫 렌더가 800px이다. 양 축에 같은 2/3 배율을 적용하고 중심선과 높이를 정렬한다. 같은 그림에서 전신 뷰마다 배율을 바꾸거나 눈만 다시 확대해 맞추지 않는다. 이후에도 같은 파일을 유지한다. 시트가 없는 각도에서는 수정 전 렌더가 기준이 된다. HTML만 다른 PC로 옮기면 그림이 보이지 않는다. 원화 공유 권한이 없는 곳에 비교 페이지와 참조 폴더를 올리지 않는다.

## 3. 판단 기록 예시

> 03판에서 정면 턱선은 채택했다. 오른쪽 65°에서만 눈 아래가 꺼져 보였다. 04판에서 아래 눈꺼풀은 고정하고 볼의 바깥쪽 깊이를 조금 늘렸다. 무채색 양옆과 정면을 다시 보니 꺼짐은 줄었으나 입꼬리가 밀렸다. 04판은 보류하고 03판의 볼 범위만 더 좁게 수정한다.

형태, 시점, 가림, 색과 표정 중 어떤 조건을 바꿨는지 기록한다. 확인할 수 없는 시점은 원화와 일치한다고 쓰지 않는다.

저장한 GLB의 실제 자세에서는 [부위별 교차와 정지 좌표 찾기](exchange.md#겹치는-부위가-많을-때)를 사용한다. 원래 연결된 면과 움직이면서 처음 닿은 부위를 구분한다. 축소한 판에서 다시 검사하고, 통과한 파일의 해시와 관찰한 앱을 기록한다.

## 여러 부위와 버전을 한 화면에서 보기

[review_gallery.py](../scripts/review_gallery.py)는 부위별로 여러 렌더를 묶는다. 같은 부위에서 비교할 구도끼리 카메라 중심, 세로 폭, 상하 각도, 화면비와 선택한 시점이 같은지 확인한 뒤 HTML을 쓴다. `views.json`과 PNG가 같이 있는 폴더를 지정한다.

```json
{
  "title": "캐릭터 비교",
  "note": "왼쪽과 오른쪽 목록에서 비교 대상을 바꾼다.",
  "sections": [
    {
      "title": "두상",
      "note": "사선에서 광대와 코끝의 깊이를 확인한다.",
      "angles": [0, 45, -45, 90],
      "runs": {
        "이전": "review/before",
        "현재": "review/after",
        "재가져오기": "review/loaded"
      }
    },
    {
      "title": "눈 감기 중간",
      "runs": {"이전": "review/eyes1/002", "현재": "review/eyes2/002"}
    }
  ]
}
```

```powershell
python (Join-Path $tools 'review_gallery.py') gallery.json --out review.html --embed
```

- 경로는 입력 JSON의 폴더 기준이다. 한 부위에 최소 두 판을 넣는다. `angles`를 생략하면 첫 번째 판의 각도를 쓴다. 기본값은 PNG에 대한 상대 링크다. `--embed`를 주면 선택한 그림을 모두 포함한 파일 하나가 된다. 공개할 파일에는 허용된 자료만 넣는다.
- 좌우 화살표로 시점을 바꾸고, 경계선을 옮겨 비교하거나 투명도를 바꾸고, 같은 위치를 확대해 본다. 조명과 자세, 손목 기준 축과 피사체의 위치가 같은지는 따로 확인한다. 동일한 카메라 값만으로 확인할 수 없는 조건이다. 각 화면에는 실제 관찰과 남겨 둔 차이를 적는다.

## 독립 제작본과 수정본 나누기

허용된 입력을 별도 작업 폴더로 모은다. 제작 중에는 비교 대상의 모델·코드·이미지·치수에 접근하지 않는다. 시트를 제작 전 한 번 기록하고 제작 직후 다시 검사한다. 표정과 자세 검수까지 끝난 원본은 편집을 멈춘 뒤 목록을 만든다. [freeze.py](../scripts/freeze.py)는 작업 폴더 안에서 지정한 파일과 디렉터리의 상대 경로, SHA-256과 기록 시각을 남긴다. 목록은 선택한 디렉터리 밖에 둔다.

```powershell
python (Join-Path $tools 'freeze.py') create inputs.json sheets
# 새 아바타 제작, 렌더, 내보내기 및 재열기
python (Join-Path $tools 'freeze.py') verify inputs.json
python (Join-Path $tools 'freeze.py') create independent.json inputs.json sheets source edit/avatar.blend stage/avatar.glb checks
python (Join-Path $tools 'freeze.py') verify independent.json
```

성공한 명령이 출력한 목록 자체의 해시는 작업 기록에도 보관한다. 이 시점부터 비교 대상은 별도 프로세스에서 읽기 전용으로 취급한다. 차이를 보고 다듬은 파일은 별도 폴더에 쓰고, 전달 전에 이전 목록을 다시 검사한다. 나중에 만든 판을 처음부터 시트만 본 결과로 소개하지 않는다.

- 경로 구분자는 `/`다. 지정한 디렉터리 아래 파일의 추가·수정·삭제도 검사한다. 이름이 바뀔 임시 파일이나 자동 백업, 패키지 캐시가 있는 곳은 필요한 파일만 고른다. 심볼릭 링크와 비어 있는 폴더는 제외한다.
- 검증은 파일 변화를 확인한다. 접근 이력이나 독립성 자체를 증명하지는 않는다. 비교 대상을 처음 연 시점과 변경한 부위를 작업 기록에 남긴다. 경로와 해시 목록에도 비공개 프로젝트 정보가 포함될 수 있다.

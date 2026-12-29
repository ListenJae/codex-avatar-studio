# 같은 카메라로 수정 전후 확인하기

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

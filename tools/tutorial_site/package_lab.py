"""Package the tutorial checkpoints; use the documented source files verbatim."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import argparse

ROOT = Path(__file__).resolve().parents[2]
RESOURCES = ROOT / 'Guides/SceneKitToRealityKit.docc/Tutorials/Resources'


def checkpoints():
    files = {
        'ClosedWorldSceneView.swift': '00-view',
        'ClosedWorld.swift': '00-world',
        'ContentView.swift': '00-content',
    }
    for stage, changes in enumerate([
        {},
        {'AssetLoader.swift': '02-01', 'RoomBuilder.swift': '03-01', 'ClosedWorld.swift': '03-room'},
        {'PigPlacement.swift': '04-01', 'ClosedWorld.swift': '04-world'},
        {'FakeSofa.swift': '06-01', 'HideAction.swift': '06-02', 'ClosedWorld.swift': '03-02', 'ClosedWorldSceneView.swift': '01-01'},
        {'NodeInspector.swift': '05-01', 'ClosedWorldSceneView.swift': '05-view'},
    ], 1):
        files.update(changes)
        yield stage, {name: RESOURCES / f'01-ClosedWorld-{key}.swift' for name, key in files.items()}


def quick_checkpoints():
    for stage in range(1, 4):
        yield stage, {
            'SceneSupport.swift': RESOURCES / 'QuickStart-SceneSupport.swift',
            'ContentView.swift': RESOURCES / f'QuickStart-0{stage}-ContentView.swift',
        }


CHAPTER_LABS = {
    2: ('OpeningTheDoor-Lab', 'Door', ['SpatialSupport.swift', 'TutorialPig.swift']),
    3: ('RealHideAndSeek-Lab', 'Hide', ['SpatialSupport.swift', 'TutorialPig.swift']),
    4: ('Comparison-Lab', 'Compare', ['ECSSceneSupport.swift', 'TutorialPig.swift', 'PatrolSystem.swift', 'PatrolMotion.swift']),
}


def chapter_checkpoints(chapter):
    _, prefix, support = CHAPTER_LABS[chapter]
    for stage in range(1, 4):
        yield stage, {
            **{name: RESOURCES / name for name in support},
            'ContentView.swift': RESOURCES / f'{prefix}-0{stage}-ContentView.swift',
        }


def package_chapter(chapter, model):
    name, prefix, support = CHAPTER_LABS[chapter]
    instructions = {
        2: """새 iOS App의 이름은 OpeningTheDoorLab입니다. Starter의 SpatialSupport.swift, TutorialPig.swift, Piggy.usdc를 이 앱 타깃에 추가하세요.
앱 타깃의 Info에서 Privacy - Camera Usage Description의 값을 ‘내 방 바닥을 찾아 돼지를 놓기 위해 카메라를 사용합니다.’로 적습니다. Signing & Capabilities에서 본인의 Team을 선택한 뒤 연결한 AR 지원 iPhone 또는 iPad로 실행하세요.

1. Answers/1 — 카메라를 허용하면 주변 영상이 보입니다.
2. Answers/2 — 바닥을 비춰 ‘수평면을 찾았습니다. 다음 단계에서 돼지를 추가하세요.’를 확인합니다.
3. Answers/3 — 찾은 바닥을 눌러 돼지를 놓습니다. 다른 바닥을 탭하면 한 마리가 그곳으로 옮겨집니다.""",
        3: """2장에서 만든 OpeningTheDoorLab을 그대로 여세요. LiDAR와 메시 재구성을 지원하는 iPhone·iPad에서 2장의 바닥 배치가 되는지 먼저 확인합니다.
2장 파일이 이미 들어 있으므로 Starter를 다시 추가할 필요가 없습니다. 2장부터 준비하려면 https://eunseo-com.github.io/2026TechMap_tutorial/chapters/2/ 를 여세요.

1. Answers/1 — 가려짐 끔. 상자 옆에서 뒤쪽 빈 바닥을 눌러 돼지를 놓고 정면으로 이동합니다.
2. Answers/2 — 가려짐 켬. 재실행했으므로 바닥을 다시 찾고 돼지를 다시 놓습니다.
3. Answers/3 — ‘실제 물체에 가려지기’ 스위치가 생깁니다. 한 번 배치한 뒤 같은 자리에서 껐다 켜며 상자와 겹치는 부분을 비교합니다.

완성 프로젝트 묶음의 RealHideAndSeekLab은 3장의 마지막 결과만 열어 보는 독립 예제입니다.""",
        4: """새 iOS App의 이름은 ComparisonLab입니다. Starter의 파일 다섯 개를 앱 타깃에 추가하고 iPhone 시뮬레이터를 고르세요.

1. Answers/1 — 바닥 위에 가만히 서 있는 돼지를 확인합니다.
2. Answers/2 — 속도 0.25m/s로 움직이는 돼지가 양 끝에서 방향을 바꿉니다.
3. Answers/3 — ‘움직이기’를 끄면 멈추고, 켜면 그 자리에서 다시 걷습니다.
마지막 과제에서는 Answers/3의 0.25를 0.1로 바꿉니다. 한쪽 끝에서 반대쪽 끝까지 시간이 약 2초에서 5초로 늘어납니다.""",
    }
    with ZipFile(RESOURCES / f'{name}.zip', 'w', ZIP_DEFLATED) as archive:
        for source in support:
            archive.write(RESOURCES/source, f'{name}/Starter/{source}')
        archive.write(model, f'{name}/Starter/Piggy.usdc')
        for stage, files in chapter_checkpoints(chapter):
            archive.write(files['ContentView.swift'], f'{name}/Answers/{stage}/ContentView.swift')
        archive.writestr(f'{name}/README.md', f'''# Chapter {chapter} 실습 자료

{instructions[chapter]}

각 번호 폴더의 ContentView.swift를 열어 그 내용만 앱의 기존 ContentView.swift에 복사하세요. Answers 폴더를 통째로 추가하면 같은 이름의 화면이 여러 번 선언됩니다.
모델 대신 분홍 상자가 뜨면 Piggy.usdc의 Target Membership을 확인하세요. 최소 iOS 버전은 17입니다.

따라 하는 순서와 확인할 그림은 https://eunseo-com.github.io/2026TechMap_tutorial/chapters/{chapter}/ 에 있습니다.
''')
    print(f'Packaged Chapter {chapter}: {name}.zip')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--model', required=True, type=Path)
    parser.add_argument('--chapter', action='append', type=int, choices=[1, 2, 3, 4])
    args = parser.parse_args()
    selected = args.chapter or [1, 2, 3, 4]
    if 1 in selected:
        with ZipFile(RESOURCES / 'ClosedWorld-Lab.zip', 'w', ZIP_DEFLATED) as archive:
            for stage, files in checkpoints():
                for name, source in files.items():
                    archive.write(source, f'ClosedWorld-Lab/Checkpoints/{stage}/{name}')
            archive.write(args.model, 'ClosedWorld-Lab/Models/Piggy.usdc')
            archive.writestr('ClosedWorld-Lab/README.md', '''# ClosedWorld 실습 자료

Xcode에서 iOS App을 만들고 Product Name ClosedWorldLab, SwiftUI, Swift를 선택하세요.
기본 ClosedWorldLabApp.swift는 그대로 둡니다.

- 튜토리얼을 처음부터 따라 할 때: Models/Piggy.usdc만 필요에 따라 추가합니다.
- 중간에 막혔을 때: Checkpoints/1~5 중 해당 구간의 Swift 파일만 사용하세요.
  같은 이름의 기존 파일은 내용을 교체하고 없는 파일만 새로 추가합니다.
  여러 Checkpoints 폴더를 한꺼번에 앱에 넣으면 중복 선언 오류가 발생합니다.
- 모델을 추가하지 않아도 분홍 상자로 모든 단계를 따라 할 수 있습니다.
- 각 구간 끝에서 시뮬레이터를 선택하고 ⌘R로 확인하세요.

1: 빈 화면 / 2: 방 / 3: 돼지 / 4: 탭 이동 / 5: 콘솔 관찰

이 자료는 튜토리얼용 축소 예제입니다. 본편 앱의 Tuist 프로젝트를 대체하지 않습니다.
''')
        with ZipFile(RESOURCES / 'ClosedWorld-QuickStart.zip', 'w', ZIP_DEFLATED) as archive:
            archive.write(RESOURCES / 'QuickStart-SceneSupport.swift', 'ClosedWorld-QuickStart/Starter/SceneSupport.swift')
            archive.write(args.model, 'ClosedWorld-QuickStart/Starter/Piggy.usdc')
            for stage, label in [(1, '01-Show'), (2, '02-Position'), (3, '03-Move')]:
                archive.write(RESOURCES / f'QuickStart-0{stage}-ContentView.swift', f'ClosedWorld-QuickStart/Answers/{label}/ContentView.swift')
            archive.writestr('ClosedWorld-QuickStart/README.md', """# 기본 실습

1. Xcode에서 ClosedWorldLab이라는 iOS App을 만듭니다. SwiftUI, Swift, Storage None을 선택합니다.
2. Starter 안의 SceneSupport.swift와 Piggy.usdc 두 파일만 앱에 추가합니다.
3. 기존 ContentView.swift를 튜토리얼의 첫 코드로 교체합니다.
4. 시뮬레이터를 선택하고 실행한 뒤 위치, 탭 이동을 차례로 바꿔 봅니다.

Answers는 막혔을 때 비교하는 전체 코드입니다. 폴더를 통째로 Xcode에 넣지 마세요.
해당 단계의 ContentView.swift 내용만 복사해 기존 파일을 교체합니다.

SceneSupport.swift는 기본 실습에서 수정하지 않습니다. 모델 파일이 빠져도 분홍 상자로 진행할 수 있습니다.
ClosedWorldLabApp.swift는 Xcode가 만든 상태로 둡니다.
""")
    for chapter in selected:
        if chapter in CHAPTER_LABS:
            package_chapter(chapter, args.model)

# 예제 4. 대본을 세로 쇼츠 영상으로 (shorts)

## 무엇을 만드나

대본 파일(`script/script.txt`)의 문장 한 줄이 화면 한 장이 되고, ffmpeg가 그 장면들을 이어 붙여
세로 1080x1920 mp4 영상 하나를 만듭니다. 무료 도구만 쓰고, 인터넷 없이도 돌아갑니다.
음성은 선택입니다 — 환경변수 `SHORTS_TTS=edge`를 주면 무료 TTS(edge-tts)로 음성을 붙입니다.

## 구조도

```mermaid
flowchart TB
    script["script/script.txt<br>(대본, 한 줄 = 한 장면)"] -->|"문장들"| render["make_video.py: build_images<br>(Pillow로 자막 이미지)"]
    render -->|"build/line-NN.png"| ffmpeg["ffmpeg<br>(이어 붙이기)"]
    ffmpeg -->|"mp4"| output["output/shorts.mp4<br>1080x1920"]
    tts["SHORTS_TTS=edge 일 때<br>edge-tts 음성(선택)"] -.->|"mp3와 길이"| ffmpeg
```

상자 이름은 실제 파일·함수 이름과 같습니다. `build_images`가 문장마다 자막 이미지를 만들고,
ffmpeg가 그 이미지들을 이어 붙입니다. 점선(음성)은 선택 사항입니다.

## 알아야 할 개념

1. 장면(scene)
   - 무엇인가: 대본 한 줄이 화면 하나가 되는 단위.
   - 왜 필요한가: 대본만 바꾸면 영상 내용이 바뀝니다. 구조가 단순해집니다.
2. Pillow
   - 무엇인가: 파이썬에서 그림을 그리는 대표 패키지.
   - 왜 필요한가: 자막을 이미지로 그릴 때 씁니다.
3. 글꼴(폰트) 파일
   - 무엇인가: 글자 모양이 담긴 파일.
   - 왜 필요한가: 한글은 한글이 들어 있는 글꼴이 필요합니다. macOS·Windows 기본 글꼴을 자동으로 찾습니다.
4. ffmpeg
   - 무엇인가: 영상·소리를 자르고 붙이는 무료 명령 도구.
   - 왜 필요한가: 이미지들을 이어 붙여 mp4 하나로 만듭니다.
5. mp4와 h264
   - 무엇인가: 영상 파일 그릇(컨테이너)과 그 안의 압축 방식(코덱).
   - 왜 필요한가: 유튜브·인스타가 기본으로 받는 조합입니다.
6. 해상도 1080x1920 (9:16)
   - 무엇인가: 세로형 짧은 영상의 표준 크기.
   - 왜 필요한가: 쇼츠·릴스 화면에 꽉 차게 보입니다.
7. fps (초당 프레임 수)
   - 무엇인가: 1초에 몇 장의 그림을 보여줄지 정하는 수.
   - 왜 필요한가: 30fps로 맞춰야 대부분의 플레이어에서 부드럽게 재생됩니다.

## AI에게 이렇게 시키면 됩니다

1. 뼈대 만들기:
   > script/script.txt의 각 줄을 한 장면으로 하는 세로 쇼츠 영상 만들기를 만들어줘. Pillow로 각 줄을 1080x1920 자막 이미지(어두운 배경, 흰 글씨, 가운데 정렬, 폭이 넘으면 줄바꿈)로 build/ 폴더에 그리고, ffmpeg로 장면마다 3초씩 이어 붙여 output/shorts.mp4 하나로 만들어줘.
2. 글꼴과 안내:
   > 한글 글꼴을 macOS(AppleSDGothicNeo)와 Windows(맑은 고딕)에서 자동으로 찾고, 못 찾으면 SHORTS_FONT 환경변수의 경로를 쓰게 해줘. ffmpeg가 없으면 설치 방법을 한국어로 안내하고 멈춰줘.
3. 음성(선택):
   > 음성은 선택으로 해줘. SHORTS_TTS=edge 환경변수를 주면 무료 TTS(edge-tts)로 줄마다 mp3를 만들고 그 길이만큼 장면을 늘려. 음성이 실패하거나 환경변수가 없으면 음성 없이 자막만으로 진행해줘.
4. 테스트 만들기:
   > tests/test_shorts.py로 대본 읽기, 장면 길이 계산, 자막 이미지 크기를 검사해줘.

## 실행 방법

macOS (터미널):

```bash
cd examples/shorts
python3 -m pip install -r requirements.txt
python3 make_video.py
```

ffmpeg가 없다면 먼저: `brew install ffmpeg`

Windows (PowerShell):

```
cd examples\shorts
python -m pip install -r requirements.txt
python make_video.py
```

ffmpeg가 없다면 먼저: `winget install ffmpeg` (설치 뒤 새 터미널을 여세요)

- 결과: `output/shorts.mp4` (세로 1080x1920).
- 대본 바꾸기: `script/script.txt`의 문장을 고치고 다시 실행. 빈 줄은 무시됩니다.
- 음성 붙이기(선택 — 인터넷 필요):
  1. `python3 -m pip install edge-tts`
  2. `edge-tts --list-voices` 로 음성 이름 목록을 확인
  3. macOS: `SHORTS_TTS=edge SHORTS_TTS_VOICE="음성이름" python3 make_video.py`
  4. Windows PowerShell: `$env:SHORTS_TTS="edge"; $env:SHORTS_TTS_VOICE="음성이름"; python make_video.py`
  - 이 음성 단계는 이 저장소 검증에서 미확인입니다(음성 서비스 상태에 따라 안내 메시지가 뜹니다).
- 테스트(저장소 맨 위에서): `python3 -m unittest tests.test_shorts -v`

## 다음에 붙일 수 있는 것

1. 배경에 그라데이션·이미지 넣기 — 자막 이미지를 그릴 때 배경만 바꾸면 됩니다.
2. BGM 한 트랙 깔기 — ffmpeg 명령에 오디오 입력 하나를 추가합니다.
3. 장면 전환 페이드 — ffmpeg의 xfade 기능으로 장면이 부드럽게 겹치게 합니다.

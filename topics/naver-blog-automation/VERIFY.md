# 검증 기록 (naver-blog-automation)

- 검증일: 2026-12-21, Python 3.9 호환 코드 (macOS 로컬에서 실행).
- 실행 위치: 저장소 맨 위 폴더. 네트워크·계정·실제 브라우저·LLM 호출 없음(표준 라이브러리 + Pillow).
- 모든 블로그 아이디·주소·수치는 수업 연습용 가상 값(`demo-blog`)입니다.

## 실행

명령(README 그대로): `python3 topics/naver-blog-automation/run.py` (2회 연속 실행 확인)

```
1 페르소나: 샘플 2편 -> 문장 10개 · 평균 19.0자 · 해요체 6 · 합니다체 4 · 이모지 1개 -> topics/naver-blog-automation/out/persona.json
2 댓글 게이트: 3건(질문 1·칭찬 1·스팸 1) -> 스팸 건너뜀 · 답글 1건 게시 · 차단 1건 · 상한 3/3 -> topics/naver-blog-automation/out/comment-gate.json
3 검색 노출: 결과 5건 중 대상 3위 (누락 데모 경고: exposure_missing) -> topics/naver-blog-automation/out/exposure.json
4 성장 리포트: 2026-12-18 ~ 2026-12-20 · 조회 580 · 공감 44 · 댓글 11 -> topics/naver-blog-automation/out/growth.md
결과: topics/naver-blog-automation/out/naver-blog-automation.md · topics/naver-blog-automation/out/preview.png
```

(종료 코드 0. `out/` 폴더에 같은 결과를 매번 덮어씁니다. `sample/`의 사본과 바이트 단위로 같습니다.)

## 검사 항목

- 페르소나: 샘플 2편에서 문장 10개·평균 19.0자·해요체 6·합니다체 4·기타 0·이모지 1개를 결정론적으로 추출.
- 댓글 게이트: 질문 1·칭찬 1·스팸 1로 분류, 스팸은 건너뜀. 반말 후보는 `comment_polite_guard`로 거부하고 마크다운을 제거한 해요체 후보를 채택. 잘못된 승인 digest는 `digest_mismatch`, 정상 승인은 상한 2/3과 최소 간격을 통과한 뒤 새 댓글 본문이 정확히 같을 때만 게시(`c-1200`). 칭찬 답글은 최소 간격 미달(`comment_interval_not_elapsed`)과 상한 도달(`comment_daily_cap_reached`)로 차단. 먼저 남은 `unknown` 시도는 상한에 계산되고 once-only(`comment_outcome_unknown`)로 다시 막힘.
- 검색 노출: fixture HTML의 데스크톱·모바일·PostView 링크를 `https://blog.naver.com/<id>/<log>`로 정규화해 5건 순위를 만들고 대상 URL 3위를 찾음. 누락 대상은 `exposure_missing` 경고.
- 성장 리포트: 지표 5행에서 기간 합계 조회 580·공감 44·댓글 11, 조회 1위 `demo-blog/101`(170회)를 계산해 `growth.md`로 출력.
- 미리보기: 흰 배경 1200x630 Pillow 이미지(`preview.png`)를 한글 글꼴로 생성.

## 테스트

`python3 -m unittest tests.test_topic_naver_blog_automation -v` → `Ran 11 tests ... OK`

## 참고

- 커밋된 결과물 사본: `sample/persona.json`, `sample/comment-gate.json`, `sample/exposure.json`, `sample/growth.md`, `sample/naver-blog-automation.md`, `sample/preview.png`, `sample/steps/` 5장(`tools/render_step_images.py`로 렌더링).

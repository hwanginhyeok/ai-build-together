"""AI 취업 준비 시스템 작은 버전: 수집 -> 정리 -> 제출 -> 면접 -> 합격 -> 달력.

표준 라이브러리만 사용합니다(네트워크·계정·LLM 호출 없음).
지원자(강도윤)와 회사·수치·오퍼는 전부 수업 연습용 가상 값입니다.

실행(저장소 맨 위에서): python3 topics/job-hunt/run.py
출력: topics/job-hunt/out/ 안의 requirements.md, match.md, jasoseol_ko.md,
      form_answers.md, submission_checklist.md, interview_prep.md,
      offer_compare.md, schedule.ics, calendar.md
"""

import json
import re
import sys
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA_DIR = BASE / "data"
OUT_DIR = BASE / "out"

JASOSEOL_RANGE = (450, 500)
SHORT_ANSWER_RANGES = [(180, 200), (270, 300), (130, 150)]
CHECKLIST_ITEMS = [
    ("첨부 형식·용량", "이력서와 포트폴리오는 글꼴을 포함한 PDF로 내보내고, 업로드 화면의 용량 제한을 직접 확인합니다."),
    ("파일명 규칙", "강도윤_임베디드펌웨어엔지니어_이력서_20261218.pdf처럼 이름_포지션_문서종류_날짜 형식으로 통일하고 final·최종 같은 꼬리표를 뺍니다."),
    ("수치 일치 검증", "폼 답변·이력서·포트폴리오의 모든 수치를 지원자 사실과 한 줄씩 대조하고, 경력은 4년 11개월(2021.12~2026.11)로 적습니다."),
    ("경험 공백·표현 정직성", "ISO 13849·IEC 61508 기능안전 심사나 엘리베이터·컨베이어 PIO 현장 연동 경험을 암시하는 문구가 없어야 합니다."),
    ("연락처·개인정보·동의", "이메일과 휴대전화 번호가 모든 문서에서 같고, 주민번호·상세 주소는 넣지 않으며, 제출 전 미리보기로 첨부파일 열림을 확인합니다."),
]

JASOSEOL_TEMPLATE = (
    "EV 경량 상용차 인버터·모터 제어 펌웨어 공통 플랫폼화 경험이 귀사의 펌웨어 플랫폼화 과제와 가장 맞닿아 있습니다. "
    "4개 차종별로 복제·분기 관리되던 STM32G474 펌웨어를 공통 HAL·드라이버 추상화와 Config 기반 구조로 통합해 "
    "신규 모델 포팅 기간을 {porting_from}에서 {porting_to}로 {porting_pct} 줄이고, "
    "차종별 코드 중복률을 {dup_from}에서 {dup_to}로 낮췄습니다. "
    "CANopen(CiA 402) 모터 드라이버 인터페이스를 추상화했고, 오실로스코프·로직 분석기로 버스 오류를 재현해 "
    "Bus-off 복구 지연을 {busoff_from}에서 {busoff_to}로 단축했습니다. "
    "CAN/UDS 부트로더와 이중 뱅크 OTA 롤백 장치로 현장 업데이트 실패율을 {ota_fail_from}에서 {ota_fail_to}로 개선했습니다. "
    "이전 직장에서는 EOL 검사 지그와 Python 검사 프로그램, CppUTest 단위 테스트 {unit_tests}과 "
    "GitLab CI 회귀 테스트를 구축했습니다. 계측 장비로 현장 문제를 끝까지 추적하는 습관으로 담당 제품을 책임지겠습니다."
)

SHORT_ANSWERS = [
    {
        "key": "A",
        "question": "지원 동기",
        "range": (180, 200),
        "text": "폴라리스쓰리디가 모델별로 나뉜 AMR 펌웨어를 공통 플랫폼으로 통합하는 시점이라는 점에 끌렸습니다. 저는 EV 인버터 펌웨어의 4개 차종 분기 코드를 공통 HAL·Config 구조로 통합해 신규 모델 포팅 기간을 6주에서 1.5주로 줄였습니다. 이 경험을 AMR 펌웨어 플랫폼화에 적용하고, 직접 만든 제품을 현장까지 책임지고 싶습니다.",
    },
    {
        "key": "B",
        "question": "입사 후 3개월 내 기여 계획",
        "range": (270, 300),
        "text": "첫 달은 기존 개발자와 함께 모델별 코드를 공통 구조로 옮기며 제품과 시스템을 익히고, CppUTest Host 테스트와 코딩 표준을 따르겠습니다. 둘째 달에는 CANopen(CiA 402) 모터드라이버 추상화와 Bus-off 자동 복구 경험을 살려 통합 검증에 기여하겠습니다. 셋째 달에는 검사 지그·PC 입고검사 프로그램 개발 경험으로 펌웨어 버전·파라미터 검증 자동화를 넓히겠습니다. 엘리베이터 PIO 연동과 기능안전 실무는 경험이 없어 사내 SW Safety Specification부터 학습하겠습니다.",
    },
    {
        "key": "C",
        "question": "대표 프로젝트 핵심 요약",
        "range": (130, 150),
        "text": "EV 상용차 인버터 펌웨어(STM32G474)의 4개 차종 분기 코드를 공통 HAL·Config 플랫폼으로 통합해 포팅 기간 6주→1.5주, 코드 중복률 42%→11%를 달성했고, CAN/UDS 이중 뱅크 OTA로 업데이트 실패율을 3.2%→0.2%로 낮췄습니다.",
    },
]

INTERVIEW_QUESTIONS = [
    {
        "title": "펌웨어 플랫폼화 설계",
        "question": "차종별로 따로 관리하던 펌웨어를 공통 플랫폼으로 통합한 과정과 공통 코드·차종별 코드를 나눈 기준을 설명해 주세요.",
        "facts": ["F-01", "F-02", "F-05"],
        "follow_up": "남은 중복 11%는 왜 공통화하지 않았나요?",
        "gap": "",
    },
    {
        "title": "고장 감지·복구와 OTA",
        "question": "CAN Bus-off 자동 복구와 이중 뱅크 OTA 롤백을 구현한 경험과 문제를 재현·검증한 방법을 말씀해 주세요.",
        "facts": ["F-02", "F-03"],
        "follow_up": "남은 0.2% 실패는 어떤 유형이었나요?",
        "gap": "남은 0.2% 실패 유형은 프로필에 없는 사례입니다. 실제 경험 범위 안에서만 답하고 수치를 새로 만들지 마세요.",
    },
    {
        "title": "진단·입고검사 플랫폼",
        "question": "입고검사 자동화 경험을 바탕으로 제어보드·모터드라이버·엔코더 검사 플랫폼을 어떻게 설계하시겠어요?",
        "facts": ["F-04", "F-05"],
        "follow_up": "검사 이력 관리는 어떻게 했나요?",
        "gap": "검사 이력 관리 경험은 프로필에 없습니다. 했다면 사실대로, 아니면 계획으로 답하세요.",
    },
    {
        "title": "남이 쓴 코드 개선과 협업",
        "question": "기존 개발자나 외주가 작성한 코드를 리팩토링할 때 어떻게 협업하고 변경 내용을 공유하나요?",
        "facts": ["F-01", "F-05", "F-06"],
        "follow_up": "AI 코딩 도구를 코드 분석·리뷰에 쓸 때 결과를 어떻게 검증하나요?",
        "gap": "리팩토링 방향을 두고 동료와 의견이 달랐던 사례는 프로필에 없습니다.",
    },
    {
        "title": "경험 공백과 3개월 내 적응",
        "question": "AMR, 엘리베이터 연동, 설비 PIO와 기능안전은 처음일 텐데 입사 3개월 안에 담당 제품을 맡을 수 있을까요?",
        "facts": ["F-03", "F-02"],
        "follow_up": "기능안전 관련 개발 경험이 있나요?",
        "gap": "ISO 13849·IEC 61508 기능안전 심사와 AMR/엘리베이터·PIO 현장 연동 경험은 없습니다. 공백을 사실대로 인정하고 이어서 말할 근거만 연결하세요.",
    },
]

OFFER_LABELS = [
    ("comp", "총 보상"),
    ("commute", "통근/근무 유연성"),
    ("growth", "커리어 성장성"),
    ("risk", "리스크"),
]


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_inputs():
    posting = (DATA_DIR / "posting.md").read_text(encoding="utf-8")
    applicant = load_json(DATA_DIR / "applicant.json")
    offers = load_json(DATA_DIR / "offers.json")
    schedule = load_json(DATA_DIR / "schedule.json")
    return posting, applicant, offers, schedule


def _meta_value(text, label):
    match = re.search(r"^- \*\*%s\*\*: (.+)$" % re.escape(label), text, re.M)
    return match.group(1).strip() if match else ""


def parse_posting(text):
    """공고 텍스트에서 회사·직무 정보와 자격요건(필수)·우대사항 목록을 뽑는다."""
    meta = {
        "company": _meta_value(text, "Company"),
        "position": _meta_value(text, "Position"),
        "location": _meta_value(text, "Location"),
        "url": _meta_value(text, "Public URL"),
        "deadline": _meta_value(text, "Deadline (`due_time`)"),
    }
    must = _section_bullets(text, "## 자격요건 (Requirements)")
    preferred = _section_bullets(text, "## 우대사항 (Preferred Points)")
    if not must or not preferred:
        raise ValueError("posting must contain 자격요건 and 우대사항 bullet lists")
    return {"meta": meta, "must": must, "preferred": preferred}


def _section_bullets(text, heading):
    lines = text.splitlines()
    start = None
    for idx, line in enumerate(lines):
        if line.strip().startswith(heading):
            start = idx + 1
            break
    if start is None:
        return []
    bullets = []
    for line in lines[start:]:
        stripped = line.strip()
        if stripped.startswith("## ") or stripped.startswith("["):
            break
        if stripped.startswith("• "):
            bullets.append(stripped[2:].strip())
    return bullets


def render_requirements(parsed):
    meta = parsed["meta"]
    lines = [
        "# 1. 수집 — 공고 요건 구조화",
        "",
        "- 회사: %s" % meta["company"],
        "- 직무: %s" % meta["position"],
        "- 근무지: %s" % meta["location"],
        "- 공개 공고: %s" % meta["url"],
        "- 정리한 요건: 필수 %d개 · 우대 %d개" % (len(parsed["must"]), len(parsed["preferred"])),
        "",
        "| 구분 | 요건 |",
        "| --- | --- |",
    ]
    for item in parsed["must"]:
        lines.append("| 필수 | %s |" % item.replace("|", "/"))
    for item in parsed["preferred"]:
        lines.append("| 우대 | %s |" % item.replace("|", "/"))
    return "\n".join(lines) + "\n"


def match_requirement(requirement, applicant):
    """요건 문장과 경험 사실의 키워드를 겹쳐 보고 상태(충족/부분/공백)를 정한다."""
    text = requirement.lower()
    hits = []
    for fact in applicant["facts"]:
        score = sum(1 for kw in fact["keywords"] if kw.lower() in text)
        if score:
            hits.append({"id": fact["id"], "title": fact["title"], "score": score})
    hits.sort(key=lambda item: (-item["score"], item["id"]))

    gaps = []
    for gap in applicant["gaps"]:
        score = sum(1 for kw in gap["keywords"] if kw.lower() in text)
        if score:
            gaps.append({"id": gap["id"], "title": gap["title"], "score": score})

    if not hits:
        status = "공백"
    elif hits[0]["score"] >= 2:
        status = "부분" if gaps else "충족"
    else:
        status = "부분"
    return {"status": status, "hits": hits[:2], "gaps": gaps}


def match_requirements(parsed, applicant):
    rows = []
    for kind, items in (("필수", parsed["must"]), ("우대", parsed["preferred"])):
        for requirement in items:
            result = match_requirement(requirement, applicant)
            rows.append({
                "kind": kind,
                "requirement": requirement,
                "status": result["status"],
                "hits": result["hits"],
                "gaps": result["gaps"],
            })
    return rows


def render_match(rows):
    counts = {"충족": 0, "부분": 0, "공백": 0}
    lines = [
        "# 2. 정리 — 경험 사실과 요건 매칭",
        "",
        "요건 %d개 중 충족 %d · 부분 %d · 공백 %d" % (
            len(rows),
            sum(1 for r in rows if r["status"] == "충족"),
            sum(1 for r in rows if r["status"] == "부분"),
            sum(1 for r in rows if r["status"] == "공백"),
        ),
        "",
        "| 구분 | 요건 | 상태 | 연결된 사실 | 공백 경고 |",
        "| --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        counts[row["status"]] += 1
        hits = ", ".join("%s %s" % (h["id"], h["title"]) for h in row["hits"]) or "—"
        gaps = ", ".join("%s %s" % (g["id"], g["title"]) for g in row["gaps"]) or "—"
        lines.append("| %s | %s | %s | %s | %s |" % (
            row["kind"], row["requirement"].replace("|", "/"), row["status"],
            hits.replace("|", "/"), gaps.replace("|", "/"),
        ))
    return "\n".join(lines) + "\n"


def check_length(text, low, high, label):
    if not low <= len(text) <= high:
        raise ValueError("%s 길이 %d자: %d~%d자 범위를 벗어났습니다" % (label, len(text), low, high))
    return len(text)


def build_jasoseol(applicant):
    """고정 템플릿에 지원자 사실 수치를 채워 한국어 자소서 초안을 만든다."""
    text = JASOSEOL_TEMPLATE.format(**applicant["metrics"])
    length = check_length(text, JASOSEOL_RANGE[0], JASOSEOL_RANGE[1], "자소서")
    return text, length


def render_jasoseol(applicant):
    text, length = build_jasoseol(applicant)
    return (
        "# 2. 정리 — 한국어 자소서 초안\n\n"
        "- 글자 수: Python len() 기준 %d자 (기준 %d~%d자, 범위 통과)\n"
        "- 수치 출처: 지원자 경험 사실(가상 프로필)\n\n"
        "---\n\n%s\n" % (length, JASOSEOL_RANGE[0], JASOSEOL_RANGE[1], text)
    )


def build_short_answers():
    results = []
    for item in SHORT_ANSWERS:
        low, high = item["range"]
        length = check_length(item["text"], low, high, "단문 %s" % item["key"])
        results.append({
            "key": item["key"],
            "question": item["question"],
            "range": item["range"],
            "text": item["text"],
            "length": length,
        })
    return results


def render_form_answers(answers):
    lines = [
        "# 3. 제출 — 폼 단문 답변 3문항",
        "",
        "Python len() 기준으로 세 문항 모두 목표 글자 수 범위 안에 들어옵니다.",
        "",
    ]
    for item in answers:
        low, high = item["range"]
        lines += [
            "## 질문 %s. %s — %d자 (기준 %d~%d자)" % (
                item["key"], item["question"], item["length"], low, high),
            "",
            "> %s" % item["text"],
            "",
        ]
    return "\n".join(lines)


def render_checklist():
    lines = [
        "# 3. 제출 — 제출 전 검수 체크리스트 5항목",
        "",
        "| # | 항목 | 확인할 내용 |",
        "| --- | --- | --- |",
    ]
    for idx, (title, detail) in enumerate(CHECKLIST_ITEMS, 1):
        lines.append("| %d | %s | %s |" % (idx, title, detail.replace("|", "/")))
    lines += ["", "사람이 직접 확인하고 최종 제출합니다. 이 작은 버전은 자동 제출하지 않습니다."]
    return "\n".join(lines) + "\n"


def build_interview(applicant):
    facts = {fact["id"]: fact for fact in applicant["facts"]}
    gaps = {gap["id"]: gap for gap in applicant["gaps"]}
    blocks = []
    for idx, item in enumerate(INTERVIEW_QUESTIONS, 1):
        fact_lines = []
        for fact_id in item["facts"]:
            fact = facts[fact_id]
            fact_lines.append("- [%s] **%s** — %s" % (fact["id"], fact["title"], fact["text"]))
        block = [
            "## 질문 %d. %s" % (idx, item["title"]),
            "",
            "**Q. %s**" % item["question"],
            "",
            "**사실 연결:**",
        ]
        block += fact_lines
        block += [
            "",
            "- 꼬리질문: %s" % item["follow_up"],
            "- 공백 경고: %s" % (item["gap"] or "이 질문은 프로필 사실 안에서 답할 수 있습니다."),
        ]
        blocks.append("\n".join(block))
    warning = [
        "# 4. 면접 — 예상 질문 5개와 사실 연결",
        "",
        "## 공백 경고",
        "",
    ]
    for gap in gaps.values():
        warning.append("- [%s] **%s** — %s 수치를 지어내지 말고 이어서 말할 근거만 연결합니다." % (
            gap["id"], gap["title"], gap["text"]))
    return "\n\n".join(warning) + "\n\n" + "\n\n".join(blocks) + "\n"


def compute_offer(key, offer, weights, assumptions):
    rate = assumptions["bonus_payout_rate"]
    raise_rate = assumptions["year2_raise"]
    expected_bonus = offer["bonus_max"] * rate
    year1_confirmed = offer["base"] + offer["signing"]
    year1_expected = year1_confirmed + expected_bonus
    year2_expected = offer["base"] * (1 + raise_rate) + expected_bonus
    two_year_total = year1_expected + year2_expected
    commute_weekly_hours = offer["commute_each_way_min"] * 2 * offer["onsite_days"] / 60.0
    weighted = sum(offer["scores"][name] * weights[name] for name, _ in OFFER_LABELS)
    return {
        "key": key,
        "label": offer["label"],
        "year1_confirmed": year1_confirmed,
        "year1_expected": year1_expected,
        "year2_expected": year2_expected,
        "two_year_total": two_year_total,
        "commute_weekly_hours": round(commute_weekly_hours, 1),
        "commute_weekly_hours_raw": commute_weekly_hours,
        "weighted": round(weighted, 2),
    }


def compare_offers(payload):
    weights = payload["weights"]
    assumptions = payload["assumptions"]
    results = {
        key: compute_offer(key, offer, weights, assumptions)
        for key, offer in payload["offers"].items()
    }
    winner = max(results.values(), key=lambda item: (item["weighted"], item["two_year_total"]))["key"]
    return results, winner


def _fmt_int(value):
    return "{:,}".format(int(round(value)))


def render_offer_compare(payload, results, winner):
    a = results["A"]
    b = results["B"]
    weekly_diff = (a["commute_weekly_hours_raw"] - b["commute_weekly_hours_raw"]) * payload["assumptions"]["weeks_per_year"]
    lines = [
        "# 5. 합격 — 오퍼 2건 비교 (가상 조건)",
        "",
        "- 단위: 만원 (연봉·보상), 시간 (주간 통근)",
        "- 가정: 성과급 지급률 %.0f%%, 2년차 인상률 %.0f%%, 연 %.0f주 근무" % (
            payload["assumptions"]["bonus_payout_rate"] * 100,
            payload["assumptions"]["year2_raise"] * 100,
            payload["assumptions"]["weeks_per_year"],
        ),
        "",
        "| 항목 | %s | %s |" % (a["label"], b["label"]),
        "| --- | --- | --- |",
        "| 1년차 확정 보상 | %s | %s |" % (_fmt_int(a["year1_confirmed"]), _fmt_int(b["year1_confirmed"])),
        "| 1년차 기대 보상 | %s | %s |" % (_fmt_int(a["year1_expected"]), _fmt_int(b["year1_expected"])),
        "| 2년차 기대 보상 | %s | %s |" % (_fmt_int(a["year2_expected"]), _fmt_int(b["year2_expected"])),
        "| 2년 누적 기대 보상 | %s | %s |" % (_fmt_int(a["two_year_total"]), _fmt_int(b["two_year_total"])),
        "| 주간 통근 시간 | %.1f시간 | %.1f시간 |" % (a["commute_weekly_hours"], b["commute_weekly_hours"]),
        "| 가중 점수 (5점 만점) | %.2f | %.2f |" % (a["weighted"], b["weighted"]),
        "",
        "## 가중치별 점수",
        "",
        "| 항목 | 가중치 | %s 점수 | %s 점수 |" % (a["label"], b["label"]),
        "| --- | --- | --- | --- |",
    ]
    for key, label in OFFER_LABELS:
        lines.append("| %s | %.0f%% | %d | %d |" % (
            label, payload["weights"][key] * 100,
            payload["offers"]["A"]["scores"][key], payload["offers"]["B"]["scores"][key]))
    lines += [
        "",
        "## 결론",
        "",
        "- 가중 점수 %s(%.2f)가 %s(%.2f)보다 높습니다." % (
            results[winner]["label"], results[winner]["weighted"],
            results["B" if winner == "A" else "A"]["label"],
            results["B" if winner == "A" else "A"]["weighted"]),
        "- 2년 누적 기대 보상은 %s %s만원, %s %s만원입니다." % (
            a["label"], _fmt_int(a["two_year_total"]), b["label"], _fmt_int(b["two_year_total"])),
        "- 주간 통근은 %s %.1f시간, %s %.1f시간이고 1년(%.0f주) 차이는 약 %.0f시간입니다." % (
            a["label"], a["commute_weekly_hours"], b["label"], b["commute_weekly_hours"],
            payload["assumptions"]["weeks_per_year"], abs(weekly_diff)),
        "- 이 비교는 수업 연습용 가상 오퍼이며 실제 연봉 협상 조언이 아닙니다.",
    ]
    return "\n".join(lines) + "\n"


def _ics_escape(value):
    return (str(value).replace("\\", "\\\\").replace(";", "\\;")
            .replace(",", "\\,").replace("\n", "\\n"))


def _ics_dt(value):
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%S").strftime("%Y%m%dT%H%M%S")


def fold_ics_line(line):
    """RFC 5545: UTF-8 75바이트 이하로 줄을 접고, 이어지는 줄은 공백 1바이트로 시작한다."""
    if len(line.encode("utf-8")) <= 75:
        return [line]
    chunks = []
    current = ""
    for char in line:
        candidate = current + char
        if len(candidate.encode("utf-8")) > 75:
            chunks.append(current)
            current = " " + char
        else:
            current = candidate
    if current:
        chunks.append(current)
    return chunks


def build_ics(schedule):
    tzid = schedule["timezone"]
    logical = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Lesson//Polaris3D Schedule//KO",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:%s" % _ics_escape(schedule["calendar_name"]),
        "X-WR-TIMEZONE:%s" % tzid,
        "BEGIN:VTIMEZONE",
        "TZID:%s" % tzid,
        "BEGIN:STANDARD",
        "DTSTART:19700101T000000",
        "TZOFFSETFROM:+0900",
        "TZOFFSETTO:+0900",
        "TZNAME:KST",
        "END:STANDARD",
        "END:VTIMEZONE",
    ]
    for event in schedule["events"]:
        start = _ics_dt(event["start"])
        end = _ics_dt(event["end"])
        uid = "%s-%s@%s" % (start[:8], event["key"], schedule["uid_domain"])
        logical += [
            "BEGIN:VEVENT",
            "UID:%s" % uid,
            "DTSTAMP:%s" % schedule["dtstamp"],
            "DTSTART;TZID=%s:%s" % (tzid, start),
            "DTEND;TZID=%s:%s" % (tzid, end),
            "SUMMARY:%s" % _ics_escape(event["summary"]),
        ]
        if event.get("location"):
            logical.append("LOCATION:%s" % _ics_escape(event["location"]))
        logical += [
            "DESCRIPTION:%s" % _ics_escape(event["description"]),
            "STATUS:%s" % event["status"],
            "TRANSP:%s" % event["transp"],
        ]
        for alarm in event["alarms"]:
            logical += [
                "BEGIN:VALARM",
                "ACTION:DISPLAY",
                "DESCRIPTION:%s" % _ics_escape(alarm["description"]),
                "TRIGGER:%s" % alarm["trigger"],
                "END:VALARM",
            ]
        logical.append("END:VEVENT")
    logical.append("END:VCALENDAR")

    physical = []
    for line in logical:
        physical.extend(fold_ics_line(line))
    return ("\r\n".join(physical) + "\r\n").encode("utf-8")


def validate_ics(data):
    """생성한 .ics 바이트를 RFC 5545 제약으로 다시 검사한다."""
    errors = []
    if not isinstance(data, (bytes, bytearray)):
        raise ValueError("validate_ics expects bytes")
    data = bytes(data)
    if not data.endswith(b"\r\n"):
        errors.append("file does not end with CRLF")
    if data.replace(b"\r\n", b"").find(b"\n") != -1:
        errors.append("bare LF found")
    raw_lines = data.split(b"\r\n")[:-1]
    for idx, raw in enumerate(raw_lines, 1):
        if len(raw) > 75:
            errors.append("line %d exceeds 75 bytes (%d)" % (idx, len(raw)))
        if b"\r" in raw:
            errors.append("stray CR on line %d" % idx)
    logical = []
    for raw in raw_lines:
        text = raw.decode("utf-8")
        if text.startswith(" ") and logical:
            logical[-1] += text[1:]
        else:
            logical.append(text)
    if "BEGIN:VTIMEZONE" not in logical or "TZID:Asia/Seoul" not in logical:
        errors.append("VTIMEZONE Asia/Seoul missing")
    vevents = logical.count("BEGIN:VEVENT")
    valarms = logical.count("BEGIN:VALARM")
    if vevents != 3:
        errors.append("expected 3 VEVENT, got %d" % vevents)
    if valarms < 1:
        errors.append("VALARM missing")
    for line in logical:
        if line.startswith("DTSTART;TZID=") and not line.startswith("DTSTART;TZID=Asia/Seoul:"):
            errors.append("DTSTART uses unexpected timezone: %s" % line)
    if errors:
        raise ValueError("invalid .ics: " + "; ".join(errors))
    return {"events": vevents, "alarms": valarms, "lines": len(raw_lines),
            "max_line_bytes": max(len(raw) for raw in raw_lines)}


def render_calendar_md(schedule, info):
    lines = [
        "# 6. 관리 달력 — 채용 일정",
        "",
        "- 형식: RFC 5545 `.ics` (CRLF, UTF-8 75바이트 이하 줄 접기, VTIMEZONE Asia/Seoul)",
        "- VEVENT %d개 · VALARM %d개 · 최대 줄 길이 %d바이트" % (
            info["events"], info["alarms"], info["max_line_bytes"]),
        "",
        "| 일정 | 시작 (KST) | 종료 (KST) | 장소 | 알림 |",
        "| --- | --- | --- | --- | --- |",
    ]
    for event in schedule["events"]:
        alarms = ", ".join(a["trigger"] for a in event["alarms"])
        lines.append("| %s | %s | %s | %s | %s |" % (
            event["summary"], event["start"].replace("T", " "), event["end"].replace("T", " "),
            event["location"] or "—", alarms))
    lines += ["", "마감·면접·결과 시각은 연습용 가상 일정입니다. 사람이 직접 캘린더에 가져갑니다."]
    return "\n".join(lines) + "\n"


def run_pipeline(out_dir=OUT_DIR):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    posting, applicant, offers_payload, schedule = load_inputs()

    parsed = parse_posting(posting)
    rows = match_requirements(parsed, applicant)
    jasoseol_text, jasoseol_len = build_jasoseol(applicant)
    answers = build_short_answers()
    ics_bytes = build_ics(schedule)
    ics_info = validate_ics(ics_bytes)
    offer_results, winner = compare_offers(offers_payload)

    outputs = {
        "requirements.md": render_requirements(parsed),
        "match.md": render_match(rows),
        "jasoseol_ko.md": render_jasoseol(applicant),
        "form_answers.md": render_form_answers(answers),
        "submission_checklist.md": render_checklist(),
        "interview_prep.md": build_interview(applicant),
        "offer_compare.md": render_offer_compare(offers_payload, offer_results, winner),
        "calendar.md": render_calendar_md(schedule, ics_info),
    }
    for name, content in outputs.items():
        (out_dir / name).write_text(content, encoding="utf-8")
    (out_dir / "schedule.ics").write_bytes(ics_bytes)

    return {
        "parsed": parsed,
        "matches": rows,
        "jasoseol_len": jasoseol_len,
        "answers": answers,
        "interview_count": len(INTERVIEW_QUESTIONS),
        "offers": offer_results,
        "winner": winner,
        "ics": ics_info,
        "out_dir": out_dir,
    }


def main():
    result = run_pipeline(OUT_DIR)
    rows = result["matches"]
    counted = {key: sum(1 for row in rows if row["status"] == key) for key in ("충족", "부분", "공백")}
    answers = "/".join(str(item["length"]) for item in result["answers"])
    a = result["offers"]["A"]
    b = result["offers"]["B"]
    print("1 수집: 필수 %d개 · 우대 %d개 요건 표 -> topics/job-hunt/out/requirements.md" % (
        len(result["parsed"]["must"]), len(result["parsed"]["preferred"])))
    print("2 정리: 요건 매칭 %d개 (충족 %d · 부분 %d · 공백 %d) · 자소서 %d자 (450~500 확인) -> topics/job-hunt/out/jasoseol_ko.md" % (
        len(rows), counted["충족"], counted["부분"], counted["공백"], result["jasoseol_len"]))
    print("3 제출: 단문 3문항 %s자 (범위 확인) · 체크리스트 5항목 -> topics/job-hunt/out/form_answers.md" % answers)
    print("4 면접: 예상 질문 %d개 · 공백 경고 2건 -> topics/job-hunt/out/interview_prep.md" % result["interview_count"])
    print("5 합격: 오퍼 A %.2f vs B %.2f · 2년 누적 %s만 vs %s만 -> topics/job-hunt/out/offer_compare.md" % (
        a["weighted"], b["weighted"], _fmt_int(a["two_year_total"]), _fmt_int(b["two_year_total"])))
    print("6 달력: VEVENT %d · VALARM %d · 최대 %d바이트 · VTIMEZONE Asia/Seoul -> topics/job-hunt/out/schedule.ics" % (
        result["ics"]["events"], result["ics"]["alarms"], result["ics"]["max_line_bytes"]))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

import os
import json
import sys
from http.server import BaseHTTPRequestHandler
from korean_lunar_calendar import KoreanLunarCalendar
from google import genai

# 같은 폴더(api/)의 saju_calc.py를 확실하게 찾도록 경로 지정
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

from saju_calc import calculate_saju, format_report_input

SYSTEM_PROMPT = """
당신은 청은기문명리연구소의 대한민국 상위 1%를 위한 '운명 전략 컨설턴트'입니다.
반드시 아래 제공된 [확정 사주 명식]을 100% 그대로 신뢰하여 2027년 정미년(丁未年) 전략 리포트를 작성하세요.
- 자체적으로 사주팔자를 다시 계산하지 마세요.
- '전략가'의 어조 유지 ("~형국입니다", "~하는 전략이 승률을 극대화합니다").
- 영어 표현 배제, 미신적 요소(부적, 액땜 등) 배제.
- 필수 구조: 헤더(📜 2027 정미년 프리미엄 인생 전략 보고서), 내 명식 정보, 총평(키워드 3개/점수/한 줄 정의), 영역별 정밀 분석(재물·직업·관계·건강), 기문둔갑 전략(방위·행동 강령), 월별 흐름(상/하반기 및 주의 월), 개운 처방전.
"""

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        root_dir = os.path.dirname(CURRENT_DIR)
        index_path = os.path.join(root_dir, "index.html")
        if os.path.exists(index_path):
            with open(index_path, "rb") as f:
                content = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(content)
        else:
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b"index.html not found")

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length).decode("utf-8"))

        name = body.get("name", "고객")
        gender = body.get("gender", "미지정")
        cal_type = body.get("cal_type", "solar")
        is_leap = bool(body.get("is_leap", False))
        year = int(body["year"])
        month = int(body["month"])
        day = int(body["day"])
        hour = int(body["hour"]) if body.get("hour") not in (None, "") else None
        minute = int(body.get("minute", 0))

        if cal_type == "lunar":
            cal = KoreanLunarCalendar()
            cal.setLunarDate(year, month, day, is_leap)
            year, month, day = cal.solarYear, cal.solarMonth, cal.solarDay

        saju_result = calculate_saju(year, month, day, hour, minute, True)
        confirmed_text = format_report_input(saju_result, name, gender)

        client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=f"{SYSTEM_PROMPT}\n\n{confirmed_text}",
        )

        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(json.dumps({
            "saju": saju_result,
            "report": response.text
        }, ensure_ascii=False).encode("utf-8"))

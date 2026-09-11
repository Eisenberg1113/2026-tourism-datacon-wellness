"""
기상청 API허브 응답 형식 확인용 테스트 스크립트.
⚠ 인증키는 .env에서만 읽고, 출력에는 절대 포함하지 않음 (URL도 출력 안 함).
"""
import os
import requests
from dotenv import load_dotenv

load_dotenv()
AUTH_KEY = os.getenv("KMA_AUTH_KEY")
if not AUTH_KEY:
    raise RuntimeError(".env에 KMA_AUTH_KEY가 없습니다.")

# 평창군 대표 좌표로 2025년 3월 기온 월자료 테스트
url = "https://apihub.kma.go.kr/api/typ01/url/sts_ta.php"
params = {
    "tm1": "202503",
    "tm2": "202503",
    "lat": "37.6",
    "lon": "128.6",
    "help": "1",
    "disp": "1",
    "authKey": AUTH_KEY,
}

resp = requests.get(url, params=params, timeout=15)
print("=== 응답 상태 코드 ===")
print(resp.status_code)
print()
print("=== 응답 본문 (그대로 복사해서 보여주세요) ===")
print(resp.text)

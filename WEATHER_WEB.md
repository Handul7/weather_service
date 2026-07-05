# 오늘 날씨 검색 웹페이지 실행 방법

이 웹페이지는 Flask 서버로 실행됩니다. 사용자가 입력한 위치를 Open-Meteo Geocoding API로 좌표 변환한 뒤, 기존 `open_meteo_today_hourly.py`의 `fetch_today_hourly_weather()` 함수로 오늘 시간별 날씨를 불러옵니다. 서버는 `matplotlib`으로 기온 그래프를 PNG 이미지로 렌더링해서 웹페이지에 표시합니다.

## 1. 가상환경 만들기

```bash
python3 -m venv .venv
```

## 2. 의존성 설치

```bash
.venv/bin/python -m pip install -r requirements.txt
```

설치되는 주요 패키지는 다음과 같습니다.

- `Flask`: 웹 서버와 API 라우팅
- `matplotlib`: 오늘 기온 그래프 생성

## 3. 웹 서버 실행

```bash
.venv/bin/python weather_web.py
```

기본 주소는 아래와 같습니다.

```text
http://127.0.0.1:8000
```

포트를 바꾸고 싶으면 다음처럼 실행합니다.

```bash
.venv/bin/python weather_web.py --port 8001
```

## 4. Vercel 배포

이 프로젝트는 Vercel의 Python Runtime과 Flask Framework Preset에 맞춰 설정되어 있습니다.

Vercel이 사용하는 주요 파일은 다음과 같습니다.

- `app.py`: Vercel이 감지하는 Flask 엔트리포인트
- `weather_web.py`: 실제 Flask 앱과 API 라우트
- `requirements.txt`: Vercel 빌드 중 설치할 Python 패키지
- `.python-version`: Vercel에서 사용할 Python 버전
- `vercel.json`: Flask Function 실행 시간과 번들 제외 설정
- `.vercelignore`: 배포에서 제외할 로컬 파일

GitHub 저장소를 Vercel 프로젝트로 연결하면 자동으로 배포할 수 있습니다. CLI로 배포하려면 Vercel CLI 로그인 후 다음 명령을 사용합니다.

```bash
vercel
```

프로덕션 배포는 다음 명령을 사용합니다.

```bash
vercel --prod
```

Vercel 로컬 개발 서버를 쓰려면 다음처럼 실행합니다.

```bash
vercel dev
```

별도의 환경 변수는 필요하지 않습니다. Open-Meteo API는 공개 API를 사용합니다.

## 5. 사용 파일

- `weather_web.py`: Flask 라우트, 위치 검색, 날씨 API 호출, 그래프 렌더링
- `app.py`: Vercel용 Flask 앱 엔트리포인트
- `weather_app.html`: 검색 화면, 결과 카드, 그래프, 시간별 날씨 표
- `open_meteo_today_hourly.py`: Open-Meteo 날씨 호출 함수
- `requirements.txt`: 실행에 필요한 Python 패키지

## 참고 API

- Open-Meteo Forecast API: https://open-meteo.com/en/docs
- Open-Meteo Geocoding API: https://open-meteo.com/en/docs/geocoding-api

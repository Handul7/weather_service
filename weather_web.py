#!/usr/bin/env python3
"""Run a small weather search web page backed by Open-Meteo."""

from __future__ import annotations

import argparse
import base64
import io
import json
import os
from datetime import datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib")
os.environ.setdefault("MPLBACKEND", "Agg")
from flask import Flask, jsonify, request, send_file

from open_meteo_today_hourly import WEATHER_CODES, fetch_today_hourly_weather


BASE_DIR = Path(__file__).resolve().parent
INDEX_FILE = BASE_DIR / "weather_app.html"
GEOCODING_API_URL = "https://geocoding-api.open-meteo.com/v1/search"
app = Flask(__name__)
app.json.ensure_ascii = False

WEATHER_CODES_KO = {
    0: "맑음",
    1: "대체로 맑음",
    2: "구름 조금",
    3: "흐림",
    45: "안개",
    48: "서리 안개",
    51: "약한 이슬비",
    53: "이슬비",
    55: "강한 이슬비",
    56: "약한 어는 이슬비",
    57: "강한 어는 이슬비",
    61: "약한 비",
    63: "비",
    65: "강한 비",
    66: "약한 어는 비",
    67: "강한 어는 비",
    71: "약한 눈",
    73: "눈",
    75: "강한 눈",
    77: "싸락눈",
    80: "약한 소나기",
    81: "소나기",
    82: "강한 소나기",
    85: "약한 눈 소나기",
    86: "강한 눈 소나기",
    95: "뇌우",
    96: "약한 우박 동반 뇌우",
    99: "강한 우박 동반 뇌우",
}


def fetch_location(location_name: str) -> dict:
    query = location_name.strip()
    if len(query) < 2:
        raise ValueError("위치 이름은 2글자 이상 입력해주세요.")

    params = {
        "name": query,
        "count": 1,
        "language": "ko",
        "format": "json",
    }
    url = f"{GEOCODING_API_URL}?{urlencode(params)}"

    try:
        with urlopen(url, timeout=10) as response:
            payload = json.load(response)
    except HTTPError as exc:
        raise RuntimeError(f"위치 검색 API가 HTTP {exc.code}을 반환했습니다.") from exc
    except URLError as exc:
        raise RuntimeError(f"위치 검색 API에 연결하지 못했습니다: {exc.reason}") from exc

    results = payload.get("results") or []
    if not results:
        raise ValueError(f"'{query}'에 해당하는 위치를 찾지 못했습니다.")

    return results[0]


def build_location_label(location: dict) -> str:
    parts = [
        location.get("name"),
        location.get("admin1"),
        location.get("country"),
    ]

    label_parts = []
    for part in parts:
        if part and part not in label_parts:
            label_parts.append(part)

    return ", ".join(label_parts)


def valid_temperature_points(data: dict) -> list[tuple[datetime, float]]:
    hourly = data["hourly"]
    points = []

    for time_text, temperature in zip(hourly["time"], hourly["temperature_2m"]):
        if temperature is not None:
            points.append((datetime.fromisoformat(time_text), float(temperature)))

    if not points:
        raise ValueError("기온 데이터가 없습니다.")

    return points


def render_temperature_chart(data: dict, location_label: str) -> str:
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt

    points = valid_temperature_points(data)
    times = [point[0] for point in points]
    temperatures = [point[1] for point in points]
    unit = data.get("hourly_units", {}).get("temperature_2m", "C")
    timezone = data.get("timezone", "local time")

    min_index = min(range(len(temperatures)), key=temperatures.__getitem__)
    max_index = max(range(len(temperatures)), key=temperatures.__getitem__)

    fig, ax = plt.subplots(figsize=(10.8, 5.2))
    fig.patch.set_facecolor("#ffffff")
    ax.set_facecolor("#fbfbf7")

    ax.plot(
        times,
        temperatures,
        color="#d94f2a",
        marker="o",
        linewidth=2.4,
        markersize=4.8,
    )
    ax.fill_between(
        times,
        temperatures,
        min(temperatures),
        color="#d94f2a",
        alpha=0.14,
    )

    for index, label in [(min_index, "Min"), (max_index, "Max")]:
        ax.annotate(
            f"{label}: {temperatures[index]:.1f}{unit}",
            xy=(times[index], temperatures[index]),
            xytext=(0, 14),
            textcoords="offset points",
            ha="center",
            fontsize=9.5,
            color="#1f2933",
            arrowprops={"arrowstyle": "->", "color": "#1f2933", "lw": 1},
        )

    ax.set_title(
        f"Today's Hourly Temperature ({timezone})",
        fontsize=14,
        pad=14,
        color="#17212b",
    )
    ax.set_xlabel("Time", color="#17212b")
    ax.set_ylabel(f"Temperature ({unit})", color="#17212b")
    ax.grid(True, linestyle="--", linewidth=0.7, alpha=0.32)
    ax.xaxis.set_major_locator(mdates.HourLocator(interval=3))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
    fig.autofmt_xdate()
    fig.tight_layout()

    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=160, bbox_inches="tight")
    plt.close(fig)
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def build_hourly_rows(data: dict) -> list[dict]:
    hourly = data["hourly"]
    rows = []

    for time_text, temperature, humidity, precipitation, code, wind_speed in zip(
        hourly["time"],
        hourly["temperature_2m"],
        hourly["relative_humidity_2m"],
        hourly["precipitation"],
        hourly["weather_code"],
        hourly["wind_speed_10m"],
    ):
        rows.append(
            {
                "time": datetime.fromisoformat(time_text).strftime("%H:%M"),
                "temperature": temperature,
                "humidity": humidity,
                "precipitation": precipitation,
                "windSpeed": wind_speed,
                "weather": WEATHER_CODES_KO.get(
                    code, WEATHER_CODES.get(code, f"Code {code}")
                ),
            }
        )

    return rows


def build_summary(data: dict) -> dict:
    hourly = data["hourly"]
    temperatures = [
        float(value) for value in hourly["temperature_2m"] if value is not None
    ]
    precipitation_values = [
        float(value) for value in hourly["precipitation"] if value is not None
    ]
    wind_values = [float(value) for value in hourly["wind_speed_10m"] if value is not None]

    if not temperatures:
        raise ValueError("기온 데이터가 없습니다.")

    return {
        "minTemperature": min(temperatures),
        "maxTemperature": max(temperatures),
        "totalPrecipitation": sum(precipitation_values),
        "maxWindSpeed": max(wind_values) if wind_values else None,
        "temperatureUnit": data.get("hourly_units", {}).get("temperature_2m", "C"),
        "precipitationUnit": data.get("hourly_units", {}).get("precipitation", "mm"),
        "windSpeedUnit": data.get("hourly_units", {}).get("wind_speed_10m", "km/h"),
    }


def build_weather_payload(location_name: str) -> dict:
    location = fetch_location(location_name)
    latitude = location["latitude"]
    longitude = location["longitude"]
    weather_data = fetch_today_hourly_weather(latitude, longitude)
    location_label = build_location_label(location)

    return {
        "location": {
            "label": location_label,
            "latitude": latitude,
            "longitude": longitude,
            "timezone": weather_data.get("timezone", location.get("timezone")),
        },
        "summary": build_summary(weather_data),
        "rows": build_hourly_rows(weather_data),
        "chart": render_temperature_chart(weather_data, location_label),
    }


@app.get("/")
@app.get("/weather_app.html")
def index():
    return send_file(INDEX_FILE)


@app.get("/api/weather")
def weather():
    location_name = request.args.get("location", "")

    try:
        payload = build_weather_payload(location_name)
    except (KeyError, RuntimeError, ValueError) as exc:
        response = jsonify({"error": str(exc)})
        response.status_code = 400
        return response

    response = jsonify(payload)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/favicon.ico")
def favicon():
    return "", 204


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Open-Meteo 기반 오늘 날씨 검색 웹페이지를 실행합니다."
    )
    parser.add_argument("--host", default="127.0.0.1", help="서버 호스트")
    parser.add_argument("--port", type=int, default=8000, help="서버 포트")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    app.run(host=args.host, port=args.port, debug=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

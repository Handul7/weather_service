#!/usr/bin/env python3
"""Fetch today's hourly weather forecast from Open-Meteo."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen


API_URL = "https://api.open-meteo.com/v1/forecast"

WEATHER_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    56: "Light freezing drizzle",
    57: "Dense freezing drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    66: "Light freezing rain",
    67: "Heavy freezing rain",
    71: "Slight snow fall",
    73: "Moderate snow fall",
    75: "Heavy snow fall",
    77: "Snow grains",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    85: "Slight snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}


def fetch_today_hourly_weather(latitude: float, longitude: float) -> dict:
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": ",".join(
            [
                "temperature_2m",
                "relative_humidity_2m",
                "precipitation",
                "weather_code",
                "wind_speed_10m",
            ]
        ),
        "forecast_days": 1,
        "timezone": "auto",
    }

    url = f"{API_URL}?{urlencode(params)}"

    try:
        with urlopen(url, timeout=10) as response:
            return json.load(response)
    except HTTPError as exc:
        raise RuntimeError(f"Open-Meteo API returned HTTP {exc.code}") from exc
    except URLError as exc:
        raise RuntimeError(f"Failed to connect to Open-Meteo: {exc.reason}") from exc


def print_hourly_weather(data: dict) -> None:
    hourly = data["hourly"]
    units = data.get("hourly_units", {})

    rows = zip(
        hourly["time"],
        hourly["temperature_2m"],
        hourly["relative_humidity_2m"],
        hourly["precipitation"],
        hourly["weather_code"],
        hourly["wind_speed_10m"],
    )

    print(f"Timezone: {data.get('timezone', 'unknown')}")
    print(
        "Time              "
        f"Temp({units.get('temperature_2m', '')})  "
        f"Humidity({units.get('relative_humidity_2m', '')})  "
        f"Rain({units.get('precipitation', '')})  "
        f"Wind({units.get('wind_speed_10m', '')})  Weather"
    )
    print("-" * 88)

    for time_text, temp, humidity, precipitation, code, wind_speed in rows:
        time_label = datetime.fromisoformat(time_text).strftime("%Y-%m-%d %H:%M")
        weather = WEATHER_CODES.get(code, f"Unknown code {code}")
        print(
            f"{time_label}  "
            f"{temp:>7}  "
            f"{humidity:>11}  "
            f"{precipitation:>7}  "
            f"{wind_speed:>7}  "
            f"{weather}"
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Open-Meteo API로 오늘의 시간별 날씨 예보를 가져옵니다."
    )
    parser.add_argument("--latitude", type=float, default=37.5665, help="위도")
    parser.add_argument("--longitude", type=float, default=126.9780, help="경도")
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    try:
        data = fetch_today_hourly_weather(args.latitude, args.longitude)
        print_hourly_weather(data)
    except (KeyError, RuntimeError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

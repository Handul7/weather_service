#!/usr/bin/env python3
"""Plot today's hourly temperature from Open-Meteo and save it as an image."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt

from open_meteo_today_hourly import fetch_today_hourly_weather


def plot_temperature(data: dict, output_path: Path) -> None:
    hourly = data["hourly"]
    times = [datetime.fromisoformat(value) for value in hourly["time"]]
    temperatures = hourly["temperature_2m"]
    unit = data.get("hourly_units", {}).get("temperature_2m", "C")
    timezone = data.get("timezone", "local time")

    min_index = min(range(len(temperatures)), key=temperatures.__getitem__)
    max_index = max(range(len(temperatures)), key=temperatures.__getitem__)

    fig, ax = plt.subplots(figsize=(12, 6))
    ax.plot(
        times,
        temperatures,
        color="#e4572e",
        marker="o",
        linewidth=2.5,
        markersize=5,
    )
    ax.fill_between(times, temperatures, min(temperatures), color="#e4572e", alpha=0.12)

    for index, label in [(min_index, "Min"), (max_index, "Max")]:
        ax.annotate(
            f"{label}: {temperatures[index]:.1f}{unit}",
            xy=(times[index], temperatures[index]),
            xytext=(0, 14),
            textcoords="offset points",
            ha="center",
            fontsize=10,
            arrowprops={"arrowstyle": "->", "color": "#333333", "lw": 1},
        )

    ax.set_title(f"Today's Hourly Temperature ({timezone})", fontsize=16, pad=16)
    ax.set_xlabel("Time")
    ax.set_ylabel(f"Temperature ({unit})")
    ax.grid(True, linestyle="--", linewidth=0.7, alpha=0.35)
    ax.xaxis.set_major_locator(mdates.HourLocator(interval=3))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
    fig.autofmt_xdate()
    fig.tight_layout()

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=160)
    plt.close(fig)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Open-Meteo API에서 오늘 시간별 기온을 가져와 그래프로 저장합니다."
    )
    parser.add_argument("--latitude", type=float, default=37.5665, help="위도")
    parser.add_argument("--longitude", type=float, default=126.9780, help="경도")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("today_temperature.png"),
        help="저장할 이미지 파일 경로",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    try:
        weather_data = fetch_today_hourly_weather(args.latitude, args.longitude)
        plot_temperature(weather_data, args.output)
    except (KeyError, RuntimeError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"Saved graph to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

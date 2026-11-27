
# ============================================================
# IX CAPITAL AI - MT5 ANIMATED CHART GENERATOR
# AMarkets MT5 | XAUUSD | 1920x1080 | MP4
# ============================================================

from pathlib import Path

import MetaTrader5 as mt5
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import matplotlib as mpl

from matplotlib.patches import Rectangle

import subprocess
import shutil
# ============================================================
# SETTINGS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

CHART_DIR = BASE_DIR / "charts"
CHART_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = CHART_DIR / "xauusd_animated.mp4"

WIDTH = 1920
HEIGHT = 1080

FPS = 12
BARS = 150

SYMBOL = "XAUUSD"
TIMEFRAME = mt5.TIMEFRAME_M5

# CapCut FFmpeg
FFMPEG_PATH = (
    r"C:\Users\ixtiyor\AppData\Local\CapCut\Apps"
    r"\7.7.0.3143\ffmpeg.exe"
)

mpl.rcParams["animation.ffmpeg_path"] = FFMPEG_PATH


# ============================================================
# MT5 CONNECTION
# ============================================================

def connect_mt5():

    if not mt5.initialize():

        raise RuntimeError(
            f"MT5 ulanmadi: {mt5.last_error()}"
        )

    print("MT5 muvaffaqiyatli ulandi")


# ============================================================
# GET REAL MT5 CANDLES
# ============================================================

def get_real_mt5_candles(
    symbol=SYMBOL,
    timeframe=TIMEFRAME,
    bars=BARS
):

    connect_mt5()

    try:

        all_symbols = mt5.symbols_get()

        if all_symbols is None:
            raise RuntimeError("MT5 instrumentlari olinmadi")

        symbol_names = [
            item.name for item in all_symbols
        ]

        # Exact symbol
        selected_symbol = None

        if symbol in symbol_names:

            selected_symbol = symbol

        else:

            # Broker suffix variantlarini tekshirish
            for item in symbol_names:

                if item.startswith(symbol):

                    selected_symbol = item
                    break

        if selected_symbol is None:

            raise RuntimeError(
                f"{symbol} MT5 da topilmadi"
            )

        print(f"Instrument: {selected_symbol}")

        if not mt5.symbol_select(
            selected_symbol,
            True
        ):

            raise RuntimeError(
                f"Instrument tanlanmadi: "
                f"{mt5.last_error()}"
            )

        # Real historical OHLC
        rates = mt5.copy_rates_from_pos(
            selected_symbol,
            timeframe,
            0,
            bars
        )

        if rates is None or len(rates) == 0:

            raise RuntimeError(
                f"Shamlar olinmadi: "
                f"{mt5.last_error()}"
            )

        df = pd.DataFrame(rates)

        df["time"] = pd.to_datetime(
            df["time"],
            unit="s"
        )

        df = df.sort_values("time").reset_index(
            drop=True
        )

        # EMA
        df["EMA20"] = df["close"].ewm(
            span=20,
            adjust=False
        ).mean()

        df["EMA50"] = df["close"].ewm(
            span=50,
            adjust=False
        ).mean()

        print(f"Olingan shamlar: {len(df)}")

        print(
            "Oxirgi narx:",
            df["close"].iloc[-1]
        )

        return df

    finally:

        mt5.shutdown()


# ============================================================
# DRAW CANDLESTICK CHART
# ============================================================

def draw_candlestick_chart(
    ax,
    df,
    title="XAUUSD | AMarkets MT5"
):

    ax.clear()

    ax.set_facecolor("#101010")

    for i, candle in enumerate(
        df.itertuples()
    ):

        # Bullish / Bearish color
        if candle.close >= candle.open:

            color = "#00C087"

        else:

            color = "#F04444"

        # Wick
        ax.plot(
            [i, i],
            [candle.low, candle.high],
            color=color,
            linewidth=1.2
        )

        # Candle body
        bottom = min(
            candle.open,
            candle.close
        )

        height = abs(
            candle.close - candle.open
        )

        if height == 0:

            height = 0.001

        candle_rect = Rectangle(
            (i - 0.3, bottom),
            0.6,
            height,
            facecolor=color,
            edgecolor=color
        )

        ax.add_patch(candle_rect)

    # EMA 20
    ax.plot(
        range(len(df)),
        df["EMA20"],
        color="#F5C542",
        linewidth=1.6,
        label="EMA 20"
    )

    # EMA 50
    ax.plot(
        range(len(df)),
        df["EMA50"],
        color="#4DA6FF",
        linewidth=1.6,
        label="EMA 50"
    )

    # Last price
    last_price = df["close"].iloc[-1]

    ax.axhline(
        last_price,
        color="white",
        linestyle="--",
        linewidth=0.8,
        alpha=0.5
    )

    # Title
    ax.set_title(
        title,
        color="white",
        fontsize=18,
        pad=15
    )

    ax.set_ylabel(
        "Price",
        color="white",
        fontsize=12
    )

    ax.tick_params(
        colors="white",
        labelsize=9
    )

    ax.grid(
        color="#333333",
        alpha=0.4
    )

    # Legend
    ax.legend(
        facecolor="#181818",
        labelcolor="white",
        loc="upper left"
    )

    # Borders
    for spine in ax.spines.values():

        spine.set_color("#555555")

    # Visible candles
    ax.set_xlim(
        max(0, len(df) - 100),
        len(df) + 2
    )

    # Price range
    low = df["low"].tail(100).min()

    high = df["high"].tail(100).max()

    padding = max(
        (high - low) * 0.08,
        0.1
    )

    ax.set_ylim(
        low - padding,
        high + padding
    )


# ============================================================
# ANIMATED MT5 CHART
# ============================================================

def create_animated_mt5_chart():

    print("\nIX CAPITAL AI")
    print("MT5 animatsiyali grafik")
    print("=" * 45)

    # Get MT5 data
    df = get_real_mt5_candles(
        symbol=SYMBOL,
        timeframe=TIMEFRAME,
        bars=BARS
    )

    # Figure
    fig, ax = plt.subplots(
        figsize=(16, 9),
        dpi=120
    )

    fig.patch.set_facecolor("#101010")

    plt.subplots_adjust(
        left=0.06,
        right=0.98,
        top=0.92,
        bottom=0.08
    )

    # Animation function
    def update(frame):

        visible = df.iloc[:frame + 1]

        draw_candlestick_chart(
            ax,
            visible,
            f"{SYMBOL} | AMarkets MT5 | M5"
        )

    # Frames
    frames = range(
        20,
        len(df)
    )

    ani = animation.FuncAnimation(
        fig,
        update,
        frames=frames,
        interval=1000 / FPS,
        repeat=False,
        cache_frame_data=False
    )

    # FFmpeg writer
    writer = animation.FFMpegWriter(
        fps=FPS,
        codec="libx264",
        bitrate=5000,
        extra_args=[
            "-pix_fmt",
            "yuv420p",
            "-preset",
            "ultrafast"
        ]
    )

    print("\nAnimatsiya render qilinmoqda...")
    print("Resolution: 1920x1080")
    print(f"FPS: {FPS}")
    print(f"Shamlar: {len(df)}")

    try:

        ani.save(
            str(OUTPUT_FILE),
            writer=writer,
            dpi=120
        )

        print("\n" + "=" * 45)
        print("VIDEO MUVAFFAQIYATLI YARATILDI")
        print("=" * 45)

        print(f"\nManzil:\n{OUTPUT_FILE}")

    finally:

        plt.close(fig)

    return OUTPUT_FILE


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    create_animated_mt5_chart()

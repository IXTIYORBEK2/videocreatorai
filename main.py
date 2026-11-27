
import MetaTrader5 as mt5
import pandas as pd
import matplotlib.pyplot as plt
import json

from pathlib import Path
from datetime import datetime


# ==========================================
# IX CAPITAL AI - ADVANCED ANALYSIS
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

TERMINAL_PATH = (
    r"C:\Program Files\AMarkets - MetaTrader 5\terminal64.exe"
)

SYMBOL = "XAUUSD"

TIMEFRAMES = {
    "M5": mt5.TIMEFRAME_M5,
    "M15": mt5.TIMEFRAME_M15,
    "H1": mt5.TIMEFRAME_H1
}

CANDLE_COUNT = 500

DATA_DIR = BASE_DIR / "data"
CHART_DIR = BASE_DIR / "charts"
LOG_DIR = BASE_DIR / "logs"

for folder in [DATA_DIR, CHART_DIR, LOG_DIR]:
    folder.mkdir(parents=True, exist_ok=True)


# ==========================================
# MT5 CONNECTION
# ==========================================

def connect_mt5():

    print("\nIX CAPITAL AI")
    print("AMarkets ga ulanmoqda...")

    if not mt5.initialize(
        path=TERMINAL_PATH,
        timeout=60000
    ):
        print("MT5 xatosi:", mt5.last_error())
        return False

    account = mt5.account_info()

    if account is None:
        print("Hisobga ulanish amalga oshmadi!")
        print(mt5.last_error())
        mt5.shutdown()
        return False

    print("AMarkets muvaffaqiyatli ulandi!")
    print("Server:", account.server)

    return True


# ==========================================
# SYMBOL
# ==========================================

def select_symbol():

    if not mt5.symbol_select(SYMBOL, True):
        print("XAUUSD topilmadi!")
        return False

    print("Instrument:", SYMBOL)

    return True


# ==========================================
# MARKET DATA
# ==========================================

def get_data(timeframe, name):

    rates = mt5.copy_rates_from_pos(
        SYMBOL,
        timeframe,
        0,
        CANDLE_COUNT
    )

    if rates is None or len(rates) < 210:
        raise ValueError(
            f"{name} uchun yetarli ma'lumot yo'q: "
            f"{mt5.last_error()}"
        )

    df = pd.DataFrame(rates)

    df["time"] = pd.to_datetime(
        df["time"],
        unit="s"
    )

    return df


# ==========================================
# INDICATORS
# ==========================================

def calculate_indicators(df):

    df = df.copy()

    # EMA
    df["EMA20"] = df["close"].ewm(
        span=20,
        adjust=False
    ).mean()

    df["EMA50"] = df["close"].ewm(
        span=50,
        adjust=False
    ).mean()

    df["EMA200"] = df["close"].ewm(
        span=200,
        adjust=False
    ).mean()

    # RSI 14
    delta = df["close"].diff()

    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.ewm(
        alpha=1 / 14,
        adjust=False,
        min_periods=14
    ).mean()

    avg_loss = loss.ewm(
        alpha=1 / 14,
        adjust=False,
        min_periods=14
    ).mean()

    rs = avg_gain / avg_loss.replace(0, float("nan"))

    df["RSI"] = 100 - (100 / (1 + rs))

    df["RSI"] = df["RSI"].fillna(50)

    # MACD
    ema12 = df["close"].ewm(
        span=12,
        adjust=False
    ).mean()

    ema26 = df["close"].ewm(
        span=26,
        adjust=False
    ).mean()

    df["MACD"] = ema12 - ema26

    df["MACD_SIGNAL"] = df["MACD"].ewm(
        span=9,
        adjust=False
    ).mean()

    # ATR 14
    previous_close = df["close"].shift(1)

    tr1 = df["high"] - df["low"]
    tr2 = (df["high"] - previous_close).abs()
    tr3 = (df["low"] - previous_close).abs()

    true_range = pd.concat(
        [tr1, tr2, tr3],
        axis=1
    ).max(axis=1)

    df["ATR"] = true_range.ewm(
        alpha=1 / 14,
        adjust=False
    ).mean()

    return df


# ==========================================
# TIMEFRAME ANALYSIS
# ==========================================

def analyze_timeframe(df, name):

    # Oxirgi yopilgan sham
    last = df.iloc[-2]

    price = float(last["close"])
    ema20 = float(last["EMA20"])
    ema50 = float(last["EMA50"])
    ema200 = float(last["EMA200"])

    rsi = float(last["RSI"])
    macd = float(last["MACD"])
    macd_signal = float(last["MACD_SIGNAL"])
    atr = float(last["ATR"])

    if price > ema50 and ema50 > ema200:
        trend = "BULLISH"

    elif price < ema50 and ema50 < ema200:
        trend = "BEARISH"

    else:
        trend = "MIXED"

    if rsi >= 70:
        rsi_state = "OVERBOUGHT"

    elif rsi <= 30:
        rsi_state = "OVERSOLD"

    else:
        rsi_state = "NEUTRAL"

    if macd > macd_signal:
        momentum = "BULLISH"

    elif macd < macd_signal:
        momentum = "BEARISH"

    else:
        momentum = "NEUTRAL"

    # So'nggi 50 ta yopilgan sham bo'yicha zonalar
    recent = df.iloc[-52:-2]

    support = float(recent["low"].min())
    resistance = float(recent["high"].max())

    return {
        "timeframe": name,
        "time": str(last["time"]),
        "price": round(price, 2),
        "ema20": round(ema20, 2),
        "ema50": round(ema50, 2),
        "ema200": round(ema200, 2),
        "rsi": round(rsi, 2),
        "rsi_state": rsi_state,
        "macd": round(macd, 4),
        "macd_signal": round(macd_signal, 4),
        "momentum": momentum,
        "atr": round(atr, 2),
        "support": round(support, 2),
        "resistance": round(resistance, 2),
        "trend": trend
    }


# ==========================================
# OVERALL MARKET ANALYSIS
# ==========================================

def analyze_market(results):

    trends = [
        results["M5"]["trend"],
        results["M15"]["trend"],
        results["H1"]["trend"]
    ]

    bullish = trends.count("BULLISH")
    bearish = trends.count("BEARISH")

    if bullish == 3:
        overall = "STRONG BULLISH"
        description = "Uch timeframe ham o'sish yo'nalishini ko'rsatmoqda."

    elif bearish == 3:
        overall = "STRONG BEARISH"
        description = "Uch timeframe ham pasayish yo'nalishini ko'rsatmoqda."

    elif bullish > bearish:
        overall = "BULLISH BIAS"
        description = "O'sish yo'nalishi ustun, lekin timeframe'lar to'liq mos emas."

    elif bearish > bullish:
        overall = "BEARISH BIAS"
        description = "Pasayish yo'nalishi ustun, lekin timeframe'lar to'liq mos emas."

    else:
        overall = "MIXED MARKET"
        description = "Bozor yo'nalishi bo'yicha aniq kelishuv mavjud emas."

    m5 = results["M5"]
    m15 = results["M15"]
    h1 = results["H1"]

    scenarios = {
        "bullish": (
            f"Narx {m5['resistance']} qarshilik zonasidan yuqorida "
            "yopilib, qayta test qilsa, o'sish ssenariysi kuzatilishi mumkin."
        ),
        "bearish": (
            f"Narx {m5['support']} qo'llab-quvvatlash zonasidan pastda "
            "yopilib, qayta test qilsa, pasayish ssenariysi kuzatilishi mumkin."
        )
    }

    return {
        "overall_trend": overall,
        "description": description,
        "bullish_timeframes": bullish,
        "bearish_timeframes": bearish,
        "scenarios": scenarios
    }


# ==========================================
# CHART
# ==========================================

def create_chart(df, analysis):

    plt.style.use("dark_background")

    fig, ax = plt.subplots(figsize=(16, 8))

    ax.plot(
        df["time"],
        df["close"],
        label="XAUUSD",
        linewidth=1.5
    )

    ax.plot(
        df["time"],
        df["EMA50"],
        label="EMA 50",
        linewidth=1.3
    )

    ax.plot(
        df["time"],
        df["EMA200"],
        label="EMA 200",
        linewidth=1.3
    )

    ax.axhline(
        analysis["support"],
        linestyle="--",
        alpha=0.7,
        label="Support"
    )

    ax.axhline(
        analysis["resistance"],
        linestyle="--",
        alpha=0.7,
        label="Resistance"
    )

    ax.set_title(
        "IX CAPITAL AI | XAUUSD M5",
        fontsize=18
    )

    ax.set_xlabel("Time")
    ax.set_ylabel("Price")

    ax.legend()
    ax.grid(alpha=0.2)

    plt.tight_layout()

    output = CHART_DIR / "xauusd_analysis.png"

    plt.savefig(
        output,
        dpi=180
    )

    plt.close()

    print("Grafik saqlandi:", output)


# ==========================================
# SAVE RESULTS
# ==========================================

def save_results(results, overall):

    report = {
        "brand": "IX CAPITAL",
        "symbol": SYMBOL,
        "generated_at": datetime.now().isoformat(),
        "overall": overall,
        "timeframes": results
    }

    output = DATA_DIR / "analysis.json"

    with open(
        output,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            ensure_ascii=False,
            indent=4
        )

    print("Tahlil JSON saqlandi:", output)


# ==========================================
# MAIN
# ==========================================

def main():

    try:

        if not connect_mt5():
            return

        if not select_symbol():
            return

        results = {}
        chart_data = None

        for name, timeframe in TIMEFRAMES.items():

            print(f"\n{name} tahlil qilinmoqda...")

            df = get_data(timeframe, name)

            df = calculate_indicators(df)

            results[name] = analyze_timeframe(
                df,
                name
            )

            if name == "M5":
                chart_data = df

        overall = analyze_market(results)

        print("\n========== IX CAPITAL ANALYSIS ==========")

        for name, result in results.items():

            print(f"\n{name}")
            print("Trend:", result["trend"])
            print("Price:", result["price"])
            print("RSI:", result["rsi"])
            print("MACD:", result["momentum"])
            print("Support:", result["support"])
            print("Resistance:", result["resistance"])

        print("\nOVERALL:", overall["overall_trend"])
        print(overall["description"])

        save_results(results, overall)

        create_chart(
            chart_data,
            results["M5"]
        )

        print("\nIX CAPITAL AI ANALYSIS COMPLETED!")

    except Exception as error:

        print("\nXATOLIK:", error)

    finally:

        mt5.shutdown()
        print("\nMT5 yopildi.")


if __name__ == "__main__":
    main()

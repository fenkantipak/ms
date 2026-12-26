import requests
import streamlit as st
import yfinance as yf
import feedparser
import pandas as pd
import plotly.express as px
from deep_translator import GoogleTranslator
from streamlit_autorefresh import st_autorefresh

st.set_page_config(page_title="พอร์ตหุ้นของฉัน", layout="wide")

# รีเฟรชหน้าเว็บเองทุก 30 วินาที
st_autorefresh(interval=30_000, key="auto")

# ราคาหุ้นและต้นทุนต่อหุ้นเป็นดอลลาร์ ต้นทุนบิตคอยน์เป็นค่าประมาณ
# มูลค่าพอร์ต กำไรขาดทุน และมูลค่าที่ถือ แสดงเป็นบาท ใช้อัตราแลกเปลี่ยนสด
PORTFOLIO = {
    "BTC-USD": {"shares": 0.001794, "avg": 70594.06},
    "SMH":     {"shares": 1.917,    "avg": 562.32},
    "TTWO":    {"shares": 0.979978, "avg": 217.85},
    "PLTR":    {"shares": 0.905616, "avg": 133.85},
    "GOOGL":   {"shares": 0.803969, "avg": 321.56},
    "BA":      {"shares": 0.989477, "avg": 181.85},
    "LMT":     {"shares": 0.271771, "avg": 530.82},
    "WST":     {"shares": 0.276524, "avg": 381.05},
    "LLY":     {"shares": 0.053831, "avg": 1377.27},
}

NEWS_URL = "https://news.google.com/rss/search?q=Wall+Street+OR+Federal+Reserve&hl=en-US&gl=US&ceid=US:en"
FINNHUB_KEY = st.secrets.get("FINNHUB_KEY", "")


@st.cache_data(ttl=60)
def usd_thb():
    """อัตราแลกเปลี่ยนดอลลาร์เป็นบาท ถ้าดึงไม่ได้ใช้ 32"""
    try:
        r = requests.get("https://api.coinbase.com/v2/exchange-rates?currency=USD", timeout=8)
        return float(r.json()["data"]["rates"]["THB"])
    except Exception:
        pass
    try:
        return float(yf.Ticker("THB=X").fast_info["last_price"])
    except Exception:
        return 32.0


@st.cache_data(ttl=20)
def live_price(sym):
    """ราคาสด: บิตคอยน์จาก Coinbase หุ้นจาก Finnhub ถ้าไม่ได้ใช้ยาฮูสำรอง"""
    try:
        if sym == "BTC-USD":
            r = requests.get("https://api.coinbase.com/v2/prices/BTC-USD/spot", timeout=8)
            return float(r.json()["data"]["amount"])
        if FINNHUB_KEY:
            r = requests.get(
                "https://finnhub.io/api/v1/quote",
                params={"symbol": sym, "token": FINNHUB_KEY},
                timeout=8,
            )
            c = r.json().get("c")
            if c:
                return float(c)
    except Exception:
        pass
    try:
        return float(yf.Ticker(sym).fast_info["last_price"])
    except Exception:
        return None


@st.cache_data(ttl=3600)
def fundamentals(sym):
    """พีอี พีบีวี ปันผล เปลี่ยนช้า ดึงจากยาฮูทุกชั่วโมง"""
    try:
        info = yf.Ticker(sym).info
    except Exception:
        info = {}
    return (
        info.get("trailingPE") or info.get("forwardPE"),
        info.get("priceToBook"),
        info.get("dividendRate"),
    )


@st.cache_data(ttl=900)
def load_news(url, n=8):
    feed = feedparser.parse(url)
    items = []
    for e in feed.entries[:n]:
        try:
            th = GoogleTranslator(source="auto", target="th").translate(e.title)
        except Exception:
            th = e.title
        items.append((th, e.link))
    return items


st.title("พอร์ตหุ้นของฉัน")
if not FINNHUB_KEY:
    st.info("ยังไม่ได้ใส่รหัส Finnhub ใน Secrets ตอนนี้ใช้ราคาจากยาฮูซึ่งอาจดีเลย์")

fx = usd_thb()

rows = []
failed = []
for sym, p in PORTFOLIO.items():
    price = live_price(sym)
    if price is None:
        failed.append(sym)
        continue
    pe, pb, rate = fundamentals(sym)
    dy = (rate / price * 100) if rate else None
    value_usd = price * p["shares"]
    pnl_usd = (price - p["avg"]) * p["shares"]
    rows.append({
        "สินทรัพย์": sym,
        "จำนวน": p["shares"],
        "ต้นทุนเฉลี่ย ($)": p["avg"],
        "ราคาล่าสุด ($)": price,
        "มูลค่า (บาท)": value_usd * fx,
        "กำไร/ขาดทุน (บาท)": pnl_usd * fx,
        "%": (price / p["avg"] - 1) * 100,
        "P/E": pe,
        "P/B": pb,
        "ปันผล %": dy,
    })

if failed:
    st.warning("ดึงราคาไม่ได้: " + ", ".join(failed))

df = pd.DataFrame(rows)

if df.empty:
    st.error("ดึงข้อมูลราคาไม่ได้ในตอนนี้")
else:
    total_value = df["มูลค่า (บาท)"].sum()
    total_pnl = df["กำไร/ขาดทุน (บาท)"].sum()
    c1, c2, c3 = st.columns(3)
    c1.metric("มูลค่าพอร์ตรวม (บาท)", f"{total_value:,.2f}")
    c2.metric("กำไร/ขาดทุนรวม (บาท)", f"{total_pnl:+,.2f}")
    c3.metric("อัตราแลกเปลี่ยน (บาท/ดอลลาร์)", f"{fx:,.2f}")

    fig = px.treemap(
        df,
        path=["สินทรัพย์"],
        values="มูลค่า (บาท)",
        color="%",
        color_continuous_scale=["#dc2626", "#1f2937", "#16a34a"],
        color_continuous_midpoint=0,
        custom_data=["%", "กำไร/ขาดทุน (บาท)"],
    )
    fig.update_traces(
        texttemplate="<b>%{label}</b><br>%{customdata[0]:+.1f}%",
        hovertemplate="<b>%{label}</b><br>%{customdata[0]:+.2f}%<br>กำไร/ขาดทุน %{customdata[1]:+,.2f} บาท<extra></extra>",
    )
    fig.update_layout(margin=dict(t=10, l=0, r=0, b=0), height=380, coloraxis_showscale=False)
    st.plotly_chart(fig, use_container_width=True)

    def color(v):
        if pd.isna(v):
            return ""
        return "color: #16a34a" if v >= 0 else "color: #dc2626"

    styled = (
        df.style
        .map(color, subset=["กำไร/ขาดทุน (บาท)", "%"])
        .format({
            "จำนวน": "{:,.6f}",
            "ต้นทุนเฉลี่ย ($)": "{:,.2f}",
            "ราคาล่าสุด ($)": "{:,.2f}",
            "มูลค่า (บาท)": "{:,.2f}",
            "กำไร/ขาดทุน (บาท)": "{:+,.2f}",
            "%": "{:+.2f}%",
            "P/E": "{:.2f}",
            "P/B": "{:.2f}",
            "ปันผล %": "{:.2f}",
        }, na_rep="-")
    )
    st.dataframe(styled, use_container_width=True, hide_index=True)

st.caption("ราคาหุ้นสหรัฐจาก Finnhub บิตคอยน์จาก Coinbase รีเฟรชทุก 30 วินาที ราคาและต้นทุนต่อหุ้นเป็นดอลลาร์ มูลค่าและกำไรขาดทุนแปลงเป็นบาทด้วยอัตราแลกเปลี่ยนวันนี้ จึงเป็นค่าประมาณ ต้นทุนบิตคอยน์ก็เป็นค่าประมาณ")

st.header("ข่าวตลาดหุ้นสหรัฐ")
for title, link in load_news(NEWS_URL):
    st.markdown(f"- [{title}]({link})")

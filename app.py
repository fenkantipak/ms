import streamlit as st
import yfinance as yf
import feedparser
import pandas as pd
import plotly.express as px
from deep_translator import GoogleTranslator

st.set_page_config(page_title="พอร์ตหุ้นของฉัน", layout="wide")

# ทุกอย่างเป็นดอลลาร์สหรัฐ
# ต้นทุนบิตคอยน์แปลงจาก 2,259,010.75 บาท ด้วยอัตราแลกเปลี่ยนประมาณ 32 บาทต่อดอลลาร์ (ค่าประมาณ)
# แก้เลขต้นทุนบิตคอยน์ได้เอง ถ้ารู้ค่าที่แม่นกว่า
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


@st.cache_data(ttl=600)
def load_row(sym):
    t = yf.Ticker(sym)
    price = None
    try:
        price = t.fast_info["last_price"]
    except Exception:
        pass
    if price is None:
        try:
            hist = t.history(period="5d")
            price = float(hist["Close"].dropna().iloc[-1])
        except Exception:
            price = None
    try:
        info = t.info
    except Exception:
        info = {}
    pe = info.get("trailingPE") or info.get("forwardPE")
    pb = info.get("priceToBook")
    rate = info.get("dividendRate")
    dy = (rate / price * 100) if (rate and price) else None
    return price, pe, pb, dy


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


st.title("พอร์ตหุ้นของฉัน (ดอลลาร์สหรัฐ)")

rows = []
failed = []
for sym, p in PORTFOLIO.items():
    price, pe, pb, dy = load_row(sym)
    if price is None:
        failed.append(sym)
        continue
    pnl = (price - p["avg"]) * p["shares"]
    pct = (price / p["avg"] - 1) * 100
    rows.append({
        "สินทรัพย์": sym,
        "จำนวน": p["shares"],
        "ต้นทุนเฉลี่ย": p["avg"],
        "ราคาล่าสุด": price,
        "กำไร/ขาดทุน": pnl,
        "%": pct,
        "P/E": pe,
        "P/B": pb,
        "ปันผล %": dy,
        "มูลค่า ($)": price * p["shares"],
    })

if failed:
    st.warning("ดึงราคาไม่ได้: " + ", ".join(failed) + " ลองกดรีเฟรชข้อมูล")

df = pd.DataFrame(rows)

if df.empty:
    st.error("ดึงข้อมูลราคาไม่ได้ในตอนนี้ ลองกดรีเฟรชข้อมูลด้านล่าง")
else:
    total_value = df["มูลค่า ($)"].sum()
    total_pnl = df["กำไร/ขาดทุน"].sum()
    c1, c2 = st.columns(2)
    c1.metric("มูลค่าพอร์ตรวม ($)", f"{total_value:,.2f}")
    c2.metric("กำไร/ขาดทุนรวม ($)", f"{total_pnl:+,.2f}")

    fig = px.treemap(
        df,
        path=["สินทรัพย์"],
        values="มูลค่า ($)",
        color="%",
        color_continuous_scale=["#dc2626", "#1f2937", "#16a34a"],
        color_continuous_midpoint=0,
        custom_data=["%", "กำไร/ขาดทุน"],
    )
    fig.update_traces(
        texttemplate="<b>%{label}</b><br>%{customdata[0]:+.1f}%",
        hovertemplate="<b>%{label}</b><br>%{customdata[0]:+.2f}%<br>กำไร/ขาดทุน %{customdata[1]:+,.2f} $<extra></extra>",
    )
    fig.update_layout(margin=dict(t=10, l=0, r=0, b=0), height=380, coloraxis_showscale=False)
    st.plotly_chart(fig, use_container_width=True)

    def color(v):
        if pd.isna(v):
            return ""
        return "color: #16a34a" if v >= 0 else "color: #dc2626"

    show = df.drop(columns=["มูลค่า ($)"])
    styled = (
        show.style
        .map(color, subset=["กำไร/ขาดทุน", "%"])
        .format({
            "จำนวน": "{:,.6f}",
            "ต้นทุนเฉลี่ย": "{:,.2f}",
            "ราคาล่าสุด": "{:,.2f}",
            "กำไร/ขาดทุน": "{:+,.2f}",
            "%": "{:+.2f}%",
            "P/E": "{:.2f}",
            "P/B": "{:.2f}",
            "ปันผล %": "{:.2f}",
        }, na_rep="-")
    )
    st.dataframe(styled, use_container_width=True, hide_index=True)

st.caption("ทุกอย่างเป็นดอลลาร์สหรัฐ ต้นทุนบิตคอยน์เป็นค่าประมาณจากอัตราแลกเปลี่ยน 32 บาทต่อดอลลาร์ ราคาอาจดีเลย์ราว 15 นาที")

st.header("ข่าวตลาดหุ้นสหรัฐ")
for title, link in load_news(NEWS_URL):
    st.markdown(f"- [{title}]({link})")

if st.button("รีเฟรชข้อมูล"):
    st.cache_data.clear()
    st.rerun()

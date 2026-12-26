import streamlit as st
import yfinance as yf
import feedparser
import pandas as pd

st.set_page_config(page_title="พอร์ตหุ้นของฉัน", layout="wide")

# จำนวนหน่วยและต้นทุนเฉลี่ยต่อหน่วย (บิตคอยน์เป็นบาท ที่เหลือเป็นดอลลาร์)
PORTFOLIO = {
    "BTC-THB": {"shares": 0.001794, "avg": 2259010.75, "cur": "THB"},
    "SMH":     {"shares": 1.917,    "avg": 562.32,     "cur": "USD"},
    "TTWO":    {"shares": 0.979978, "avg": 217.85,     "cur": "USD"},
    "PLTR":    {"shares": 0.905616, "avg": 133.85,     "cur": "USD"},
    "GOOGL":   {"shares": 0.803969, "avg": 321.56,     "cur": "USD"},
    "BA":      {"shares": 0.989477, "avg": 181.85,     "cur": "USD"},
    "LMT":     {"shares": 0.271771, "avg": 530.82,     "cur": "USD"},
    "WST":     {"shares": 0.276524, "avg": 381.05,     "cur": "USD"},
    "LLY":     {"shares": 0.053831, "avg": 1377.27,    "cur": "USD"},
}

NEWS_FEEDS = {
    "ข่าวหุ้นไทย": "https://news.google.com/rss/search?q=%E0%B8%AB%E0%B8%B8%E0%B9%89%E0%B8%99&hl=th&gl=TH&ceid=TH:th",
    "ข่าวตลาดสหรัฐ": "https://news.google.com/rss/search?q=Wall+Street+OR+Federal+Reserve&hl=en-US&gl=US&ceid=US:en",
}


@st.cache_data(ttl=600)
def load_row(sym):
    t = yf.Ticker(sym)
    price = None
    try:
        price = t.fast_info["last_price"]
    except Exception:
        pass
    try:
        info = t.info
    except Exception:
        info = {}
    pe = info.get("trailingPE") or info.get("forwardPE")
    pb = info.get("priceToBook")
    # ปันผลต่อปีหารด้วยราคา เพื่อเลี่ยงค่าที่ยาฮูส่งมาเพี้ยน
    rate = info.get("dividendRate")
    dy = (rate / price * 100) if (rate and price) else None
    return price, pe, pb, dy


@st.cache_data(ttl=900)
def load_news(url, n=8):
    feed = feedparser.parse(url)
    return [(e.title, e.link) for e in feed.entries[:n]]


st.title("พอร์ตหุ้นของฉัน")

rows = []
for sym, p in PORTFOLIO.items():
    price, pe, pb, dy = load_row(sym)
    if price is None:
        rows.append({"สินทรัพย์": sym, "สถานะ": "ดึงข้อมูลไม่ได้"})
        continue
    pnl = (price - p["avg"]) * p["shares"]
    pct = (price / p["avg"] - 1) * 100
    rows.append({
        "สินทรัพย์": f"{sym} ({p['cur']})",
        "จำนวน": p["shares"],
        "ต้นทุนเฉลี่ย": p["avg"],
        "ราคาล่าสุด": price,
        "กำไร/ขาดทุน": pnl,
        "%": pct,
        "P/E": pe,
        "P/B": pb,
        "ปันผล %": dy,
    })

df = pd.DataFrame(rows)


def color(v):
    if pd.isna(v):
        return ""
    return "color: #16a34a" if v >= 0 else "color: #dc2626"


if "%" in df.columns:
    styled = (
        df.style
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
else:
    st.dataframe(df, use_container_width=True, hide_index=True)

st.caption("กำไรขาดทุนของบิตคอยน์เป็นบาท ที่เหลือเป็นดอลลาร์ ไม่ได้รวมกัน ราคาอาจดีเลย์ราว 15 นาที")

st.header("ข่าววันนี้")
for name, url in NEWS_FEEDS.items():
    st.subheader(name)
    for title, link in load_news(url):
        st.markdown(f"- [{title}]({link})")

if st.button("รีเฟรชข้อมูล"):
    st.cache_data.clear()
    st.rerun()

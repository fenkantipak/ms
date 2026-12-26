import streamlit as st
import yfinance as yf
import feedparser
import pandas as pd
import plotly.express as px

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
    rate = info.get("dividendRate")
    dy = (rate / price * 100) if (rate and price) else None
    return price, pe, pb, dy


@st.cache_data(ttl=900)
def load_news(url, n=8):
    feed = feedparser.parse(url)
    return [(e.title, e.link) for e in feed.entries[:n]]


@st.cache_data(ttl=3600)
def load_fx():
    # อัตราแลกเปลี่ยนดอลลาร์เป็นบาท ใช้คำนวณขนาดช่องในฮีตแมปให้เทียบกันได้
    try:
        return yf.Ticker("THB=X").fast_info["last_price"]
    except Exception:
        return 35.0


st.title("พอร์ตหุ้นของฉัน")

fx = load_fx()
rows = []
for sym, p in PORTFOLIO.items():
    price, pe, pb, dy = load_row(sym)
    if price is None:
        continue
    pnl = (price - p["avg"]) * p["shares"]
    pct = (price / p["avg"] - 1) * 100
    value = price * p["shares"]
    value_thb = value if p["cur"] == "THB" else value * fx
    rows.append({
        "สินทรัพย์": sym,
        "สกุล": p["cur"],
        "จำนวน": p["shares"],
        "ต้นทุนเฉลี่ย": p["avg"],
        "ราคาล่าสุด": price,
        "กำไร/ขาดทุน": pnl,
        "%": pct,
        "P/E": pe,
        "P/B": pb,
        "ปันผล %": dy,
        "มูลค่า (บาท)": value_thb,
    })

df = pd.DataFrame(rows)

if df.empty:
    st.error("ดึงข้อมูลราคาไม่ได้ในตอนนี้ ลองกดรีเฟรชข้อมูลด้านล่าง")
else:
    # ฮีตแมป: ขนาดช่อง = มูลค่าที่ถือ สี = % กำไรขาดทุน
    fig = px.treemap(
        df,
        path=["สินทรัพย์"],
        values="มูลค่า (บาท)",
        color="%",
        color_continuous_scale=["#dc2626", "#1f2937", "#16a34a"],
        color_continuous_midpoint=0,
        custom_data=["%", "กำไร/ขาดทุน", "สกุล"],
    )
    fig.update_traces(
        texttemplate="<b>%{label}</b><br>%{customdata[0]:+.1f}%",
        hovertemplate="<b>%{label}</b><br>%{customdata[0]:+.2f}%<br>กำไร/ขาดทุน %{customdata[1]:+,.2f} %{customdata[2]}<extra></extra>",
    )
    fig.update_layout(margin=dict(t=10, l=0, r=0, b=0), height=380, coloraxis_showscale=False)
    st.plotly_chart(fig, use_container_width=True)

    def color(v):
        if pd.isna(v):
            return ""
        return "color: #16a34a" if v >= 0 else "color: #dc2626"

    show = df.drop(columns=["มูลค่า (บาท)"])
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

st.caption("กำไรขาดทุนของบิตคอยน์เป็นบาท ที่เหลือเป็นดอลลาร์ ไม่ได้รวมกัน ขนาดช่องในฮีตแมปคำนวณจากมูลค่าที่ถือแปลงเป็นบาท ราคาอาจดีเลย์ราว 15 นาที")

st.header("ข่าววันนี้")
for name, url in NEWS_FEEDS.items():
    st.subheader(name)
    for title, link in load_news(url):
        st.markdown(f"- [{title}]({link})")

if st.button("รีเฟรชข้อมูล"):
    st.cache_data.clear()
    st.rerun()

import streamlit as st
import pandas as pd
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
for directory in (
    PROJECT_ROOT,
    PROJECT_ROOT / "Dashboard)",
    PROJECT_ROOT / "rules",
):
    sys.path.insert(0, str(directory))

from crew_engine import run_fashion_crew

# Page Config
st.set_page_config(
    page_title="EasyShop Fashion Assistant",
    page_icon="🛍️",
    layout="wide"
)

# Custom CSS for 60+ Accessibility (Large Fonts, High Contrast, Clear Buttons)
st.markdown("""
    <style>
    html, body, [class*="css"] {
        font-size: 19px !important;
    }
    .stButton > button {
        width: 100%;
        height: 60px;
        font-size: 22px !important;
        font-weight: bold !important;
        background-color: #1B4F72 !important;
        color: white !important;
        border-radius: 10px !important;
    }
    .winner-card {
        background-color: #E8F8F5;
        border-left: 8px solid #117A65;
        padding: 24px;
        border-radius: 10px;
        margin-bottom: 20px;
        color: #0E2F2B;
    }
    .payment-box {
        background-color: #FEF9E7;
        border: 2px solid #F1C40F;
        padding: 24px;
        border-radius: 10px;
        color: #2C2204;
    }
    </style>
""", unsafe_allow_html=True)

# Header
st.title("🛍️ EasyShop: Automatic Fashion Finder & Helper")
st.write("Tell us what you are looking for in simple words. We will compare **Amazon, Flipkart, Myntra, and Ajio** for you automatically.")

st.divider()

# Simple 1-Step Input Form
with st.container():
    col1, col2 = st.columns([2, 1])
    with col1:
        item_query = st.text_input(
            "1. What would you like to buy?",
            placeholder="e.g., Pure cotton floral kurta for women, or lightweight walking shoes"
        )
    with col2:
        size = st.selectbox("2. Select Your Size", ["S", "M", "L", "XL", "XXL", "Free Size"])

    col3, col4 = st.columns(2)
    with col3:
        budget = st.slider("3. Maximum Budget (₹)", min_value=500, max_value=10000, value=2000, step=100)
    with col4:
        payment_pref = st.radio(
            "4. How do you prefer to pay?",
            ["Cash on Delivery (Pay when it arrives)", "UPI (GPay / PhonePe / Paytm)", "Debit / Credit Card"],
            horizontal=False
        )

    search_clicked = st.button("🔍 Find the Best Option For Me")

# Execution & Dashboard Display
if search_clicked:
    if not item_query.strip():
        st.warning("Please type what item you would like to buy in Box 1 above.")
    else:
        missing_keys = [
            name
            for name in ("GEMINI_API_KEY", "SERPER_API_KEY")
            if not os.getenv(name)
        ]
        if missing_keys:
            st.error(
                "Missing API configuration: "
                + ", ".join(missing_keys)
                + ". Add the keys to `.env` in the `senior_fashion_assistant` folder."
            )
        else:
            try:
                with st.status("⏳ Our helper agents are checking all 4 stores for you...", expanded=True) as status:
                    st.write("🔎 Checking Amazon, Flipkart, Myntra, and Ajio...")
                    st.write("⚖️ Comparing prices, fabric comfort, and easy return policies...")
                    report = run_fashion_crew(item_query, size, budget, payment_pref)
                    status.update(label="✅ Comparison Complete!", state="complete", expanded=False)
            except Exception as exc:
                st.error(f"The shopping search failed: {exc}")
                report = None

        if report:
            st.divider()
            # 1. Best Overall Winner Card
            st.subheader("🏆 Our Top Recommendation For You")
            st.markdown(f"""
                <div class="winner-card">
                    <h2 style="margin-top:0;">{report.best_product_title}</h2>
                    <p style="font-size:22px;"><strong>Best Store:</strong> {report.best_overall_platform} &nbsp;|&nbsp; <strong>Price:</strong> ₹{report.best_price_inr:,.0f}</p>
                    <p><strong>Why we picked this:</strong> {report.why_this_is_best}</p>
                </div>
            """, unsafe_allow_html=True)

            # 2. Comparative Dashboard (Metrics + Chart + Table)
            st.subheader("📊 Side-by-Side Store Comparison Dashboard")
            
            df = pd.DataFrame([opt.model_dump() for opt in report.all_options])
            
            # Top KPI Row
            kpi_cols = st.columns(len(df))
            for idx, row in df.iterrows():
                with kpi_cols[idx]:
                    st.metric(
                        label=f"{row['platform']}",
                        value=f"₹{row['price_inr']:,.0f}",
                        delta=f"Rating: {row['rating']}"
                    )

            # Price Bar Chart & Clean Table
            chart_col, table_col = st.columns([1, 1.5])
            with chart_col:
                st.write("**Price Comparison (Lower is Better)**")
                st.bar_chart(df.set_index("platform")["price_inr"])

            with table_col:
                st.write("**Details & Return Policy Check**")
                display_df = df[["platform", "product_name", "price_inr", "delivery_and_return", "comfort_score"]]
                display_df.columns = ["Store", "Item", "Price (₹)", "Return Policy", "Comfort (/10)"]
                st.dataframe(display_df, use_container_width=True, hide_index=True)

            st.divider()

            # 3. Assisted Checkout & Payment Guide
            st.subheader("💳 Easy Step-by-Step Buying & Payment Assistant")
            
            # Find the winner's direct link
            winner_link = next(
                (opt.direct_url for opt in report.all_options if opt.platform.lower() == report.best_overall_platform.lower()),
                report.all_options[0].direct_url
            )

            pay_col1, pay_col2 = st.columns([1, 1.5])
            with pay_col1:
                st.info(f"**Step 1:** Click the button below to open **{report.best_overall_platform}** directly to your item.")
                st.link_button(f"👉 Open {report.best_overall_platform} & Buy Now", winner_link)
                st.caption("Opens safely in a new tab. No searching required.")

            with pay_col2:
                steps_html = "".join([f"<li style='margin-bottom:10px;'>{step}</li>" for step in report.payment_safety_steps])
                st.markdown(f"""
                    <div class="payment-box">
                        <h4 style="margin-top:0;">How to complete your {payment_pref} safely:</h4>
                        <ol>{steps_html}</ol>
                    </div>
                """, unsafe_allow_html=True)
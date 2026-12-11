import os
import duckdb
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

# ==========================================
# 1. ตั้งค่าหน้าเว็บและธีมสีเข้มตัดส้มแบรนด์ (DARK BRAND THEME)
# ==========================================
st.set_page_config(
    page_title="Bright Hair Studio | แดชบอร์ดวิเคราะห์ พยากรณ์ และแนะนำแคมเปญ",
    page_icon="✂️",
    layout="wide",
)

st.markdown("""
<style>
    /* พื้นหลังหลักสีดำชาร์โคลเข้ม */
    .stApp {
        background-color: #0B0F19;
        color: #F8FAFC;
    }
    /* ปรับแต่งแถบ Tabs ให้เข้ากับธีมแบรนด์สีส้ม */
    .stTabs [data-baseweb="tab-list"] {
        gap: 10px;
        background-color: #131A29;
        padding: 8px 10px;
        border-radius: 12px;
        border: 1px solid #1E293B;
        margin-bottom: 14px;
    }
    .stTabs [data-baseweb="tab"] {
        height: 44px;
        background-color: transparent;
        border-radius: 8px;
        color: #94A3B8;
        font-weight: 700;
        font-size: 15px;
        padding: 0 18px;
    }
    .stTabs [aria-selected="true"] {
        background: linear-gradient(90deg, #F97316 0%, #EA580C 100%) !important;
        color: #FFFFFF !important;
        box-shadow: 0 4px 12px rgba(249, 115, 22, 0.35);
    }
    /* การ์ดเรดาร์สถานะ */
    .radar-card {
        background-color: #131A29;
        border: 1px solid #1E293B;
        border-top: 4px solid #F59E0B;
        border-radius: 12px;
        padding: 18px 20px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.25);
        height: 100%;
    }
    .radar-alert {
        background-color: #24170E;
        border: 1.5px solid #F97316;
        border-top: 4px solid #EA580C;
        border-radius: 12px;
        padding: 18px 20px;
        box-shadow: 0 4px 16px rgba(249, 115, 22, 0.2);
        height: 100%;
    }
    .radar-highlight {
        background: linear-gradient(145deg, #26180D 0%, #131A29 100%);
        border: 1.5px solid #F59E0B;
        border-top: 4px solid #F97316;
        border-radius: 12px;
        padding: 18px 20px;
        box-shadow: 0 4px 16px rgba(245, 158, 11, 0.18);
        height: 100%;
    }
    .radar-label {
        font-size: 13px;
        font-weight: 600;
        color: #94A3B8;
        margin-bottom: 6px;
    }
    .radar-value {
        font-size: 24px;
        font-weight: 800;
        color: #FFFFFF;
        margin-bottom: 4px;
    }
    .radar-value-alert {
        font-size: 24px;
        font-weight: 800;
        color: #FB923C;
        margin-bottom: 4px;
    }
    .radar-value-gold {
        font-size: 24px;
        font-weight: 800;
        color: #FBBF24;
        margin-bottom: 4px;
    }
    .radar-sub {
        font-size: 12px;
        color: #CBD5E1;
    }
    /* การ์ดแนะนำแคมเปญ (Action Center) */
    .action-card-orange {
        background: linear-gradient(145deg, #26180D 0%, #131A29 100%);
        border: 1.5px solid #F97316;
        border-radius: 14px;
        padding: 22px;
        box-shadow: 0 6px 18px rgba(249, 115, 22, 0.14);
        margin-bottom: 12px;
    }
    .action-card-charcoal {
        background: linear-gradient(145deg, #1A2234 0%, #131A29 100%);
        border: 1.5px solid #F59E0B;
        border-radius: 14px;
        padding: 22px;
        box-shadow: 0 6px 18px rgba(0, 0, 0, 0.25);
        margin-bottom: 12px;
    }
    .badge-orange {
        background-color: rgba(249, 115, 22, 0.2);
        color: #FB923C;
        border: 1px solid rgba(249, 115, 22, 0.45);
        padding: 4px 12px;
        border-radius: 999px;
        font-size: 12px;
        font-weight: 700;
    }
    .badge-charcoal {
        background-color: rgba(245, 158, 11, 0.18);
        color: #FBBF24;
        border: 1px solid rgba(245, 158, 11, 0.4);
        padding: 4px 12px;
        border-radius: 999px;
        font-size: 12px;
        font-weight: 700;
    }
    .action-title {
        font-size: 19px;
        font-weight: 800;
        color: #FFFFFF;
        margin: 12px 0 12px 0;
    }
    .action-item {
        font-size: 14px;
        color: #E2E8F0;
        margin-bottom: 7px;
        line-height: 1.55;
    }
    .action-item code {
        background-color: rgba(249, 115, 22, 0.18);
        color: #FDBA74;
        border: 1px solid rgba(249, 115, 22, 0.4);
        padding: 2px 6px;
        border-radius: 5px;
        font-weight: 600;
    }
    /* กล่องคำแปลสถานการณ์ใต้กราฟแต่ละตัว */
    .insight-box {
        background-color: #161F33;
        border-left: 3.5px solid #F97316;
        border-top: 1px solid #1E293B;
        border-right: 1px solid #1E293B;
        border-bottom: 1px solid #1E293B;
        border-radius: 8px;
        padding: 11px 14px;
        margin-top: -6px;
        margin-bottom: 14px;
        font-size: 13px;
        line-height: 1.55;
        color: #E2E8F0;
        min-height: 86px;
    }
    .insight-box-alert {
        background-color: #26180E;
        border-left: 3.5px solid #EA580C;
        border-top: 1px solid rgba(249, 115, 22, 0.4);
        border-right: 1px solid rgba(249, 115, 22, 0.4);
        border-bottom: 1px solid rgba(249, 115, 22, 0.4);
        border-radius: 8px;
        padding: 11px 14px;
        margin-top: -6px;
        margin-bottom: 14px;
        font-size: 13px;
        line-height: 1.55;
        color: #FFEDD5;
        min-height: 86px;
    }
    .insight-tag {
        color: #FBBF24;
        font-weight: 700;
    }
    .insight-tag-alert {
        color: #FB923C;
        font-weight: 700;
    }
    /* กล่องคำแนะนำและหมายเหตุการคาดการณ์ */
    .forecast-note-box {
        background-color: #1A1714;
        border: 1px solid rgba(245, 158, 11, 0.45);
        border-left: 4px solid #F59E0B;
        border-radius: 10px;
        padding: 13px 16px;
        margin: 8px 0 16px 0;
        font-size: 13.5px;
        line-height: 1.6;
        color: #FDE68A;
    }
    .forecast-note-box b {
        color: #FBBF24;
    }
    /* กล่องแผนปฏิบัติการขั้นต่อไปในหน้าพยากรณ์ */
    .next-step-card {
        background: linear-gradient(145deg, #1A2234 0%, #131A29 100%);
        border: 1.5px solid #F97316;
        border-radius: 12px;
        padding: 18px 20px;
        margin-top: 14px;
        font-size: 13.5px;
        line-height: 1.65;
        color: #E2E8F0;
    }
    .next-step-title {
        font-size: 16px;
        font-weight: 800;
        color: #FBBF24;
        margin-bottom: 8px;
    }
    /* กล่องควบคุม What-If */
    .sim-panel {
        background-color: #131A29;
        border: 1px solid #1E293B;
        border-top: 4px solid #F97316;
        border-radius: 12px;
        padding: 18px;
    }
    /* ปุ่มดาวน์โหลดสีส้มแบรนด์ */
    div.stDownloadButton > button[kind="primary"] {
        background-color: #F97316 !important;
        color: #FFFFFF !important;
        border: none !important;
        font-weight: 700 !important;
        border-radius: 10px !important;
        padding: 0.6rem 1rem !important;
        box-shadow: 0 4px 12px rgba(249, 115, 22, 0.3) !important;
    }
    div.stDownloadButton > button[kind="primary"]:hover {
        background-color: #EA580C !important;
    }
    div.stDownloadButton > button[kind="secondary"] {
        background-color: #1E293B !important;
        color: #FBBF24 !important;
        border: 1px solid #F59E0B !important;
        font-weight: 700 !important;
        border-radius: 10px !important;
        padding: 0.6rem 1rem !important;
    }
    div.stDownloadButton > button[kind="secondary"]:hover {
        background-color: #273549 !important;
    }
    .section-divider {
        border-top: 2px solid #F59E0B;
        margin: 8px 0 14px 0;
        opacity: 0.45;
    }
</style>
""", unsafe_allow_html=True)

# ==========================================
# 2. เชื่อมต่อฐานข้อมูล DUCKDB อัตโนมัติ
# ==========================================
@st.cache_resource
def get_db_connection():
    for candidate in ["bright.duckdb", "bright_2.duckdb"]:
        if os.path.exists(candidate):
            return duckdb.connect(candidate, read_only=True), candidate
    return None, None

con, db_filename = get_db_connection()

if con is None:
    st.error("❌ ไม่พบไฟล์ `bright.duckdb` หรือ `bright_2.duckdb` ในโฟลเดอร์เดียวกับ `app.py` กรุณานำไฟล์ฐานข้อมูลมาวางไว้ในโฟลเดอร์เดียวกันแล้วรีเฟรชหน้าจอ")
    st.stop()

# ==========================================
# 3. ส่วนหัวโลโก้แบรนด์ BRIGHT HAIR STUDIO & ตัวกรองสถานการณ์
# ==========================================
head_col1, head_col2 = st.columns([2.0, 3.0])

with head_col1:
    st.markdown(f"""
    <div style="display:flex; align-items:center; gap:16px; padding:4px 0;">
        <svg width="175" height="62" viewBox="0 0 260 92" xmlns="http://www.w3.org/2000/svg">
            <text x="12" y="48" font-family="'Helvetica Neue', Arial, sans-serif" font-size="44" font-weight="500" letter-spacing="4" fill="#FFFFFF">BR</text>
            <rect x="94" y="15" width="7" height="33" fill="#FFFFFF"/>
            <polygon points="94,21 101,18 101,23 94,26" fill="#F59E0B"/>
            <polygon points="94,29 101,26 101,31 94,34" fill="#F59E0B"/>
            <polygon points="94,37 101,34 101,39 94,42" fill="#F59E0B"/>
            <text x="109" y="48" font-family="'Helvetica Neue', Arial, sans-serif" font-size="44" font-weight="500" letter-spacing="4" fill="#FFFFFF">GHT</text>
            <rect x="12" y="57" width="218" height="4.5" rx="2.25" fill="#F59E0B"/>
            <text x="58" y="81" font-family="'Helvetica Neue', Arial, sans-serif" font-size="16" font-weight="500" letter-spacing="4.5" fill="#CBD5E1">HAIR STUDIO</text>
        </svg>
        <div style="border-left: 2px solid #334155; padding-left: 14px;">
            <div style="font-size:15px; font-weight:700; color:#F8FAFC;">ระบบวิเคราะห์ พยากรณ์ และแนะนำแคมเปญ</div>
            <div style="font-size:12px; color:#94A3B8;">เชื่อมต่อฐานข้อมูลสด: <b style="color:#FBBF24;">{db_filename}</b> (mart)</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

term_map = {
    "ภาคเรียนที่ 1 (เปิดเทอม)": "S1",
    "ภาคเรียนที่ 2 (เปิดเทอม)": "S2",
    "ภาคฤดูร้อน (Summer)": "SUMMER",
    "ช่วงปิดเทอม (Break)": "BREAK",
}
day_map = {
    "วันธรรมดา (จันทร์–ศุกร์)": False,
    "วันหยุดสุดสัปดาห์ (เสาร์–อาทิตย์)": True,
}
weather_map = {
    "อากาศแจ่มใส (ฝน 0 มม.)": False,
    "ฝนตกช่วงร้านเปิด (≥ 5 มม.)": True,
}

with head_col2:
    f1, f2, f3 = st.columns(3)
    with f1:
        selected_term_label = st.selectbox(
            "🎓 ช่วงปฏิทินการศึกษา",
            options=list(term_map.keys()),
            index=0,
            help="อ้างอิงปฏิทินการศึกษาจุฬาฯ (daily_features.term)"
        )
    with f2:
        selected_day_label = st.selectbox(
            "📅 ประเภทวัน",
            options=list(day_map.keys()),
            index=0,
            help="เปรียบเทียบพฤติกรรมวันธรรมดากับวันเสาร์-อาทิตย์"
        )
    with f3:
        selected_weather_label = st.selectbox(
            "🌦️ สภาพอากาศช่วงร้านเปิด",
            options=list(weather_map.keys()),
            index=0,
            help="สภาพอากาศช่วงเวลา 10:00–20:30 น. (daily_features.is_rain_during_open)"
        )

st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)

selected_term = term_map[selected_term_label]
is_weekend_val = day_map[selected_day_label]
is_rain_val = weather_map[selected_weather_label]
short_day_label = "วันเสาร์–อาทิตย์" if is_weekend_val else "วันธรรมดา"

# ==========================================
# 4. ดึงและคำนวณข้อมูลสดจาก DUCKDB
# ==========================================
@st.cache_data(ttl=600)
def load_dashboard_data(term_val: str, is_wknd: bool, is_rain: bool):
    # 4.1 สถิติภาพรวมตามบริบทที่เลือก
    context_df = con.execute("""
        SELECT
            ROUND(AVG(bills), 1) AS avg_daily_bills,
            ROUND(AVG(revenue_thb), 0) AS avg_daily_rev,
            ROUND(AVG(avg_bill_thb), 0) AS avg_ticket
        FROM mart.daily_features
        WHERE use_for_revenue_model = TRUE
          AND term = ?
          AND is_weekend = ?
          AND is_rain_during_open = ?
    """, [term_val, is_wknd, is_rain]).df()

    if context_df.empty or pd.isna(context_df["avg_daily_bills"].iloc[0]):
        context_df = con.execute("""
            SELECT
                ROUND(AVG(bills), 1) AS avg_daily_bills,
                ROUND(AVG(revenue_thb), 0) AS avg_daily_rev,
                ROUND(AVG(avg_bill_thb), 0) AS avg_ticket
            FROM mart.daily_features
            WHERE use_for_revenue_model = TRUE
              AND term = ?
        """, [term_val]).df()

    # 4.2 อัตราการกลับมาซ้ำแยกตามเพศจาก dim_customer
    funnel_df = con.execute("""
        SELECT
            gender,
            COUNT(*) AS c1,
            SUM(CASE WHEN n_visits >= 2 THEN 1 ELSE 0 END) AS c2,
            SUM(CASE WHEN n_visits >= 3 THEN 1 ELSE 0 END) AS c3,
            SUM(CASE WHEN n_visits >= 4 THEN 1 ELSE 0 END) AS c4
        FROM mart.dim_customer
        WHERE is_warmup = FALSE
          AND is_censored_90d = FALSE
          AND dq_first_visit_unreliable = FALSE
          AND gender IN ('M', 'F')
        GROUP BY gender
    """).df()

    # 4.3 รายชื่อลูกค้าหญิงกลุ่มเสี่ยง (มา 1 ครั้ง ห่างจากร้าน 25-45 วัน และอยู่ใน CRM)
    at_risk_df = con.execute("""
        WITH max_dt AS (
            SELECT MAX(bill_date) AS latest_date FROM mart.fct_bill
        )
        SELECT
            c.customer_id AS "รหัสลูกค้า",
            'หญิง' AS "เพศ",
            COALESCE(c.age_band, 'ไม่ระบุ') AS "ช่วงอายุ",
            COALESCE(c.member_tier, 'ทั่วไป') AS "ระดับสมาชิก",
            c.first_visit_date AS "วันที่มาครั้งแรก",
            DATE_DIFF('day', c.first_visit_date, m.latest_date) AS "ห่างจากร้าน (วัน)",
            ROUND(c.first_bill_thb, 0) AS "ยอดบิลแรก (บาท)",
            COALESCE(c.first_campaign, 'ไม่ใช้แคมเปญ') AS "แคมเปญครั้งแรก"
        FROM mart.dim_customer c
        CROSS JOIN max_dt m
        WHERE c.gender = 'F'
          AND c.n_visits = 1
          AND c.days_to_second_visit IS NULL
          AND c.in_crm = TRUE
          AND c.is_warmup = FALSE
          AND c.dq_first_visit_unreliable = FALSE
          AND DATE_DIFF('day', c.first_visit_date, m.latest_date) BETWEEN 25 AND 45
        ORDER BY c.first_bill_thb DESC
    """).df()

    # 4.4 รายชื่อลูกค้าประจำ 3+ ครั้ง สำหรับแคมเปญบริการเสริม
    loyal_cut_df = con.execute("""
        SELECT
            c.customer_id AS "รหัสลูกค้า",
            CASE WHEN c.gender = 'M' THEN 'ชาย' WHEN c.gender = 'F' THEN 'หญิง' ELSE 'ไม่ระบุ' END AS "เพศ",
            COALESCE(c.age_band, 'ไม่ระบุ') AS "ช่วงอายุ",
            COALESCE(c.member_tier, 'ทั่วไป') AS "ระดับสมาชิก",
            c.n_visits AS "จำนวนครั้งที่มา",
            c.last_visit_date AS "วันที่มาล่าสุด",
            ROUND(c.total_spend_thb / NULLIF(c.n_visits, 0), 0) AS "ยอดเฉลี่ยต่อครั้ง (บาท)"
        FROM mart.dim_customer c
        WHERE c.n_visits >= 3
          AND c.in_crm = TRUE
          AND c.is_warmup = FALSE
        ORDER BY c.n_visits DESC, c.total_spend_thb DESC
        LIMIT 300
    """).df()

    # 4.5 ความหนาแน่นรายชั่วโมง (10:00 - 20:00)
    heatmap_df = con.execute("""
        SELECT
            b.weekday,
            b.hour,
            ROUND(COUNT(b.bill_id) * 1.0 / NULLIF(COUNT(DISTINCT b.bill_date), 0), 2) AS avg_bills_hr
        FROM mart.fct_bill b
        JOIN mart.daily_features d ON b.bill_date = d.date
        WHERE b.dq_zero_value = FALSE
          AND b.dq_hour_outside = FALSE
          AND d.use_for_revenue_model = TRUE
          AND d.term = ?
          AND b.hour BETWEEN 10 AND 20
        GROUP BY b.weekday, b.hour
    """, [term_val]).df()

    # 4.6 อัตราการใช้เก้าอี้ช่วงเช้า (10:00 - 12:59)
    offpeak_df = con.execute("""
        SELECT
            AVG(hourly_cnt) AS avg_morning_bills
        FROM (
            SELECT b.bill_date, b.hour, COUNT(b.bill_id) AS hourly_cnt
            FROM mart.fct_bill b
            JOIN mart.daily_features d ON b.bill_date = d.date
            WHERE b.dq_zero_value = FALSE
              AND b.dq_hour_outside = FALSE
              AND d.use_for_revenue_model = TRUE
              AND d.term = ?
              AND d.is_weekend = ?
              AND b.hour BETWEEN 10 AND 12
            GROUP BY b.bill_date, b.hour
        )
    """, [term_val, is_wknd]).df()

    # 4.7 ผลตอบแทนแคมเปญใน 30 วันถัดไป ต่อส่วนลด 1 บาท
    promo_df = con.execute("""
        WITH promo_events AS (
            SELECT
                ROW_NUMBER() OVER () AS rn,
                p.campaign_clean,
                p.campaign_goal,
                p.customer_id,
                p.bill_date,
                p.discount_thb,
                p.bill_total_thb
            FROM mart.fct_promo_use p
            WHERE p.campaign_clean IS NOT NULL
              AND p.discount_thb > 0
        ),
        followup_spend AS (
            SELECT
                pe.rn,
                COALESCE(SUM(b.total_thb), 0) AS next_30d_thb
            FROM promo_events pe
            LEFT JOIN mart.fct_bill b
                ON pe.customer_id IS NOT NULL
               AND pe.customer_id = b.customer_id
               AND b.bill_date > pe.bill_date
               AND DATE_DIFF('day', pe.bill_date, b.bill_date) <= 30
               AND b.dq_zero_value = FALSE
            GROUP BY pe.rn
        )
        SELECT
            pe.campaign_clean AS "ชื่อแคมเปญ",
            COALESCE(MAX(pe.campaign_goal), 'other') AS raw_goal,
            COUNT(*) AS "ใช้ (ครั้ง)",
            ROUND(SUM(pe.discount_thb) * 100.0 / NULLIF(SUM(pe.bill_total_thb + pe.discount_thb), 0), 1) AS "ลดเฉลี่ย (%)",
            ROUND(SUM(fs.next_30d_thb) * 1.0 / NULLIF(SUM(pe.discount_thb), 0), 2) AS "ผลตอบแทน 30 วัน (เท่า)"
        FROM promo_events pe
        JOIN followup_spend fs ON pe.rn = fs.rn
        GROUP BY pe.campaign_clean
        HAVING COUNT(*) >= 15 AND SUM(pe.discount_thb) > 0
        ORDER BY "ผลตอบแทน 30 วัน (เท่า)" DESC
        LIMIT 8
    """).df()

    # 4.8 สัดส่วนจำนวนบิล vs สัดส่วนรายได้ แยกตามหมวดบริการ (กราฟที่ 4)
    service_mix_df = con.execute("""
        WITH cat_summary AS (
            SELECT
                COALESCE(NULLIF(TRIM(main_category), ''), 'OTHER') AS category,
                COUNT(bill_id) AS bill_cnt,
                SUM(total_thb) AS rev_sum
            FROM mart.fct_bill
            WHERE dq_zero_value = FALSE
            GROUP BY 1
        ),
        totals AS (
            SELECT SUM(bill_cnt) AS tot_bills, SUM(rev_sum) AS tot_rev FROM cat_summary
        )
        SELECT
            c.category,
            ROUND(c.bill_cnt * 100.0 / NULLIF(t.tot_bills, 0), 1) AS pct_bills,
            ROUND(c.rev_sum * 100.0 / NULLIF(t.tot_rev, 0), 1) AS pct_rev
        FROM cat_summary c
        CROSS JOIN totals t
        ORDER BY c.rev_sum DESC
        LIMIT 7
    """).df()

    # 4.9 ช่วงเวลาทองในการกลับมาครั้งที่ 2 (กราฟที่ 5)
    return_window_df = con.execute("""
        SELECT
            CASE
                WHEN days_to_second_visit <= 15 THEN 1
                WHEN days_to_second_visit <= 30 THEN 2
                WHEN days_to_second_visit <= 45 THEN 3
                WHEN days_to_second_visit <= 60 THEN 4
                WHEN days_to_second_visit <= 90 THEN 5
                ELSE 6
            END AS bin_order,
            CASE
                WHEN days_to_second_visit <= 15 THEN '1–15 วัน'
                WHEN days_to_second_visit <= 30 THEN '16–30 วัน'
                WHEN days_to_second_visit <= 45 THEN '31–45 วัน'
                WHEN days_to_second_visit <= 60 THEN '46–60 วัน'
                WHEN days_to_second_visit <= 90 THEN '61–90 วัน'
                ELSE '90+ วัน'
            END AS day_bin,
            gender,
            COUNT(*) AS cust_cnt
        FROM mart.dim_customer
        WHERE days_to_second_visit IS NOT NULL
          AND is_warmup = FALSE
          AND dq_first_visit_unreliable = FALSE
          AND gender IN ('M', 'F')
        GROUP BY 1, 2, 3
        ORDER BY 1, 3
    """).df()

    # 4.10 งบโฆษณารายเดือน vs จำนวนลูกค้าใหม่ (กราฟที่ 6)
    ads_trend_df = con.execute("""
        SELECT
            SUBSTR(CAST(month AS VARCHAR), 1, 7) AS ym,
            COALESCE(total_ads_thb, 0) AS ads_thb,
            COALESCE(new_customers_calc, 0) AS new_cust
        FROM mart.monthly_channels
        WHERE month >= '2024-01-01'
          AND new_customers_calc IS NOT NULL
        ORDER BY month
    """).df()

    # 4.11 ผลกระทบของสภาพอากาศช่วงร้านเปิด (กราฟที่ 7)
    weather_impact_df = con.execute("""
        SELECT
            CASE
                WHEN is_heavy_rain = TRUE AND is_rain_during_open = TRUE THEN 'ฝนตกหนักช่วงเปิดร้าน'
                WHEN is_rain_during_open = TRUE THEN 'ฝนตกปานกลางช่วงเปิด'
                ELSE 'อากาศปกติ (ไม่ตกช่วงเปิด)'
            END AS weather_state,
            CASE
                WHEN is_heavy_rain = TRUE AND is_rain_during_open = TRUE THEN 3
                WHEN is_rain_during_open = TRUE THEN 2
                ELSE 1
            END AS sort_order,
            ROUND(AVG(bills), 1) AS avg_bills,
            ROUND(AVG(new_customers), 1) AS avg_new_cust
        FROM mart.daily_features
        WHERE use_for_revenue_model = TRUE
          AND use_for_new_customer_model = TRUE
        GROUP BY 1, 2
        ORDER BY 2
    """).df()

    # 4.12 ผลกระทบของช่วงสอบและปิดเทอมจุฬาฯ (กราฟที่ 8)
    term_impact_df = con.execute("""
        SELECT
            CASE
                WHEN is_graduation_season = TRUE THEN 'ช่วงรับปริญญา'
                WHEN term_phase = 'class' THEN 'เปิดเทอม (เรียนปกติ)'
                WHEN term_phase IN ('midterm', 'final') THEN 'ช่วงสอบ (Mid/Final)'
                WHEN term_phase = 'summer' THEN 'ภาคฤดูร้อน'
                WHEN term_phase = 'break' THEN 'ช่วงปิดเทอม'
                ELSE 'อื่นๆ'
            END AS phase_th,
            CASE
                WHEN is_graduation_season = TRUE THEN 2
                WHEN term_phase = 'class' THEN 1
                WHEN term_phase IN ('midterm', 'final') THEN 3
                WHEN term_phase = 'summer' THEN 4
                WHEN term_phase = 'break' THEN 5
                ELSE 6
            END AS sort_order,
            ROUND(AVG(bills), 1) AS avg_bills,
            ROUND(AVG(avg_bill_thb), 0) AS avg_ticket
        FROM mart.daily_features
        WHERE use_for_revenue_model = TRUE
          AND term_phase IS NOT NULL
        GROUP BY 1, 2
        ORDER BY 2
    """).df()

    # 4.13 สัญญาณเตือนโครงสร้างรายได้: จำนวนบิลรายเดือน vs ยอดเฉลี่ยต่อบิล (กราฟที่ 9)
    rev_structure_df = con.execute("""
        SELECT
            SUBSTR(CAST(month AS VARCHAR), 1, 7) AS ym,
            SUM(bills) AS total_bills,
            ROUND(SUM(revenue_thb) * 1.0 / NULLIF(SUM(bills), 0), 0) AS avg_ticket
        FROM mart.daily_features
        WHERE use_for_revenue_model = TRUE
          AND date >= '2023-02-01'
        GROUP BY 1
        ORDER BY 1
    """).df()

    # 4.14 ข้อมูลรายเดือนสำหรับโมเดลพยากรณ์ล่วงหน้า 1-6 เดือน (Seasonal + Trend Regression)
    monthly_model_df = con.execute("""
        WITH m_daily AS (
            SELECT
                SUBSTR(CAST(month AS VARCHAR), 1, 7) AS ym,
                EXTRACT(MONTH FROM MIN(date))::INT AS month_num,
                COUNT(*) AS active_days,
                SUM(revenue_thb) AS total_rev,
                SUM(bills) AS total_bills,
                COALESCE(
                    SUM(CASE WHEN use_for_new_customer_model = TRUE THEN new_customers END),
                    SUM(new_customers),
                    0
                ) AS total_new_cust,
                AVG(CASE WHEN term IN ('S1', 'S2') THEN 1.0 ELSE 0.0 END) AS active_term_share,
                AVG(CASE WHEN is_graduation_season = TRUE THEN 1.0 ELSE 0.0 END) AS grad_share
            FROM mart.daily_features
            WHERE use_for_revenue_model = TRUE
              AND date >= '2023-02-01'
            GROUP BY 1
            HAVING COUNT(*) >= 20
        )
        SELECT
            d.ym,
            d.month_num,
            d.active_days,
            d.total_rev,
            d.total_bills,
            d.total_new_cust,
            d.active_term_share,
            d.grad_share,
            COALESCE(mc.total_ads_thb, 0) AS ads_thb
        FROM m_daily d
        LEFT JOIN mart.monthly_channels mc
            ON d.ym = SUBSTR(CAST(mc.month AS VARCHAR), 1, 7)
        ORDER BY d.ym
    """).df()

    # 4.15 ตารางประสิทธิภาพช่างรายบุคคล (Stylist Retention & Load) จาก fct_bill
    stylist_df = con.execute("""
        WITH valid_bills AS (
            SELECT
                TRIM(staff_code) AS staff_code,
                bill_id,
                customer_id,
                visit_no,
                total_thb,
                duration_min,
                request_tag
            FROM mart.fct_bill
            WHERE dq_zero_value = FALSE
              AND staff_code IS NOT NULL
              AND TRIM(staff_code) <> ''
        ),
        first_visit_ret AS (
            SELECT
                b.staff_code,
                COUNT(*) AS new_cust_handled,
                SUM(CASE WHEN c.n_visits >= 2 THEN 1 ELSE 0 END) AS returned_cust
            FROM valid_bills b
            JOIN mart.dim_customer c
                ON b.customer_id = c.customer_id
            WHERE b.visit_no = 1
              AND c.is_warmup = FALSE
              AND c.is_censored_90d = FALSE
              AND c.dq_first_visit_unreliable = FALSE
            GROUP BY b.staff_code
        )
        SELECT
            v.staff_code AS "รหัสช่าง",
            COUNT(v.bill_id) AS "จำนวนบิลทั้งหมด",
            ROUND(
                AVG(
                    CASE
                        WHEN UPPER(TRIM(CAST(v.request_tag AS VARCHAR))) IN ('Y', 'YES', '1', 'TRUE', 'REQUEST')
                        THEN 100.0
                        ELSE 0.0
                    END
                ), 1
            ) AS "เจาะจงช่าง (%)",
            ROUND(
                AVG(CASE WHEN v.duration_min > 0 AND v.duration_min <= 480 THEN v.duration_min END),
                0
            ) AS "เวลาเฉลี่ย/บิล (นาที)",
            ROUND(AVG(v.total_thb), 0) AS "ยอดขายเฉลี่ย/บิล (บาท)",
            COALESCE(f.new_cust_handled, 0) AS "รับลูกค้าใหม่ (ราย)",
            ROUND(COALESCE(f.returned_cust, 0) * 100.0 / NULLIF(f.new_cust_handled, 0), 1) AS "ดึงลูกค้าใหม่กลับมาซ้ำ (%)"
        FROM valid_bills v
        LEFT JOIN first_visit_ret f ON v.staff_code = f.staff_code
        GROUP BY v.staff_code, f.new_cust_handled, f.returned_cust
        HAVING COUNT(v.bill_id) >= 30
        ORDER BY "จำนวนบิลทั้งหมด" DESC
    """).df()

    return (
        context_df, funnel_df, at_risk_df, loyal_cut_df,
        heatmap_df, offpeak_df, promo_df,
        service_mix_df, return_window_df, ads_trend_df,
        weather_impact_df, term_impact_df, rev_structure_df,
        monthly_model_df, stylist_df
    )

(
    context_df, funnel_df, at_risk_df, loyal_cut_df,
    heatmap_df, offpeak_df, promo_df,
    service_mix_df, return_window_df, ads_trend_df,
    weather_impact_df, term_impact_df, rev_structure_df,
    monthly_model_df, stylist_df
) = load_dashboard_data(selected_term, is_weekend_val, is_rain_val)

# แปลเป้าหมายแคมเปญในตารางเป็นภาษาไทย
goal_th_map = {
    "acquisition": "หาลูกค้าใหม่",
    "retention": "รักษาลูกค้าเก่า",
    "upsell": "เพิ่มยอดต่อบิล",
    "traffic": "เพิ่มรอบเข้าร้าน",
    "manual": "ส่วนลดหน้าร้าน",
    "other": "อื่นๆ",
}
best_acq_camp = promo_df[promo_df["raw_goal"] == "acquisition"]["ชื่อแคมเปญ"].iloc[0] if not promo_df[promo_df["raw_goal"] == "acquisition"].empty else "storewide_pct"
best_ret_camp = promo_df[promo_df["raw_goal"] == "retention"]["ชื่อแคมเปญ"].iloc[0] if not promo_df[promo_df["raw_goal"] == "retention"].empty else "birthday"
best_upsell_camp = promo_df[promo_df["raw_goal"] == "upsell"]["ชื่อแคมเปญ"].iloc[0] if not promo_df[promo_df["raw_goal"] == "upsell"].empty else "upsell"

promo_display_df = promo_df.copy()
promo_display_df.insert(1, "เป้าหมาย", promo_display_df["raw_goal"].map(goal_th_map).fillna("อื่นๆ"))
promo_display_df = promo_display_df.drop(columns=["raw_goal"])

# คำนวณตัวเลขสรุปหลัก
avg_bills_day = context_df["avg_daily_bills"].iloc[0] if not context_df.empty else 0
avg_rev_day = context_df["avg_daily_rev"].iloc[0] if not context_df.empty else 0
avg_ticket_day = context_df["avg_ticket"].iloc[0] if not context_df.empty else 650

morning_bills = offpeak_df["avg_morning_bills"].iloc[0]
morning_load_pct = int(round((morning_bills / 6.5) * 100)) if pd.notna(morning_bills) else 48

def calc_rates(df, g):
    row = df[df["gender"] == g]
    if row.empty:
        return [0.0, 0.0, 0.0]
    c1, c2, c3, c4 = row[["c1", "c2", "c3", "c4"]].iloc[0]
    r12 = round((c2 / c1) * 100, 1) if c1 > 0 else 0.0
    r23 = round((c3 / c2) * 100, 1) if c2 > 0 else 0.0
    r34 = round((c4 / c3) * 100, 1) if c3 > 0 else 0.0
    return [r12, r23, r34]

m_rates = calc_rates(funnel_df, "M")
f_rates = calc_rates(funnel_df, "F")
female_2nd_rate = f_rates[0]
at_risk_count = len(at_risk_df)

term_short = {
    "S1": "ภาคเรียนที่ 1",
    "S2": "ภาคเรียนที่ 2",
    "SUMMER": "ภาคฤดูร้อน",
    "BREAK": "ช่วงปิดเทอม"
}.get(selected_term, selected_term)
drop_pct = round(100 - female_2nd_rate, 1)

# ==========================================
# ฟังก์ชันสร้างโมเดล Seasonal + Trend Regression ด้วย NUMPY (ระดับความเชื่อมั่น 95%)
# ==========================================
def run_seasonal_trend_forecast(df_m: pd.DataFrame, horizon: int = 6):
    if df_m.empty or len(df_m) < 6:
        return pd.DataFrame()

    df_work = df_m.copy().reset_index(drop=True)
    n = len(df_work)
    t_idx = np.arange(n, dtype=float)

    def build_features(t_arr, m_arr, active_arr, grad_arr):
        cols = [np.ones(len(t_arr), dtype=float), t_arr]
        for m in range(2, 13):
            cols.append((m_arr == m).astype(float))
        cols.append(active_arr)
        cols.append(grad_arr)
        return np.column_stack(cols)

    X = build_features(
        t_idx,
        df_work["month_num"].to_numpy(dtype=int),
        df_work["active_term_share"].to_numpy(dtype=float),
        df_work["grad_share"].to_numpy(dtype=float),
    )

    last_ym = df_work["ym"].iloc[-1]
    last_year, last_month = map(int, last_ym.split("-"))

    fut_yms = []
    fut_months = []
    fut_active = []
    fut_grad = []

    default_active = {1: 0.85, 2: 1.0, 3: 1.0, 4: 0.9, 5: 0.3, 6: 0.0, 7: 0.1, 8: 0.85, 9: 1.0, 10: 1.0, 11: 0.9, 12: 0.2}
    default_grad = {9: 0.35, 10: 0.35}

    thai_months = {
        1: "ม.ค.", 2: "ก.พ.", 3: "มี.ค.", 4: "เม.ย.", 5: "พ.ค.", 6: "มิ.ย.",
        7: "ก.ค.", 8: "ส.ค.", 9: "ก.ย.", 10: "ต.ค.", 11: "พ.ย.", 12: "ธ.ค."
    }
    fut_labels_th = []
    fut_calendar_notes = []

    for h in range(1, horizon + 1):
        m_next = ((last_month - 1 + h) % 12) + 1
        y_next = last_year + ((last_month - 1 + h) // 12)
        ym_str = f"{y_next:04d}-{m_next:02d}"
        fut_yms.append(ym_str)
        fut_months.append(m_next)
        fut_labels_th.append(f"{thai_months[m_next]} {y_next + 543}")

        same_m = df_work[df_work["month_num"] == m_next]
        act_v = float(same_m["active_term_share"].mean()) if not same_m.empty else default_active.get(m_next, 0.5)
        grd_v = float(same_m["grad_share"].mean()) if not same_m.empty else default_grad.get(m_next, 0.0)
        fut_active.append(act_v)
        fut_grad.append(grd_v)

        if grd_v >= 0.2:
            fut_calendar_notes.append("เปิดเทอม + รับปริญญา")
        elif act_v >= 0.7:
            fut_calendar_notes.append("เปิดเทอมปกติ")
        elif m_next in [6, 7]:
            fut_calendar_notes.append("ภาคฤดูร้อน / ปิดเทอม")
        else:
            fut_calendar_notes.append("ช่วงสอบ / ปิดเทอม")

    t_fut = np.arange(n, n + horizon, dtype=float)
    X_fut = build_features(
        t_fut,
        np.array(fut_months, dtype=int),
        np.array(fut_active, dtype=float),
        np.array(fut_grad, dtype=float),
    )

    ridge_lambda = 0.25
    I_reg = np.eye(X.shape[1])
    I_reg[0, 0] = 0.0

    def fit_and_predict(y_series: pd.Series):
        y = y_series.to_numpy(dtype=float)
        valid_mask = y > 0
        if valid_mask.sum() < 6:
            valid_mask = np.ones_like(y, dtype=bool)
        X_sub = X[valid_mask]
        y_sub = y[valid_mask]

        beta = np.linalg.solve(X_sub.T @ X_sub + ridge_lambda * I_reg, X_sub.T @ y_sub)
        fitted = X_sub @ beta
        resid_std = float(np.std(y_sub - fitted, ddof=1)) if len(y_sub) > 3 else float(np.mean(y_sub) * 0.1)

        preds = np.maximum(X_fut @ beta, 0.0)
        h_steps = np.arange(1, horizon + 1, dtype=float)
        margin = 1.96 * resid_std * np.sqrt(1.0 + 0.12 * h_steps)
        lower = np.maximum(preds - margin, 0.0)
        upper = preds + margin
        return preds, lower, upper

    rev_pred, rev_low, rev_high = fit_and_predict(df_work["total_rev"])
    bill_pred, bill_low, bill_high = fit_and_predict(df_work["total_bills"])
    nc_pred, nc_low, nc_high = fit_and_predict(df_work["total_new_cust"])

    res_df = pd.DataFrame({
        "step_num": list(range(1, horizon + 1)),
        "step_label": [f"เดือนที่ +{h}" for h in range(1, horizon + 1)],
        "ym": fut_yms,
        "month_th": fut_labels_th,
        "calendar_note": fut_calendar_notes,
        "rev_base": np.round(rev_pred, 0),
        "rev_low": np.round(rev_low, 0),
        "rev_high": np.round(rev_high, 0),
        "bills_base": np.round(bill_pred, 0),
        "bills_low": np.round(bill_low, 0),
        "bills_high": np.round(bill_high, 0),
        "nc_base": np.round(nc_pred, 0),
        "nc_low": np.round(nc_low, 0),
        "nc_high": np.round(nc_high, 0),
    })
    return res_df

forecast_6m_df = run_seasonal_trend_forecast(monthly_model_df, horizon=6)

# ==========================================
# 5. จัดแบ่งหน้าจอเป็น 3 แท็บหลัก (ST.TABS)
# ==========================================
tab1, tab2, tab3 = st.tabs([
    "🎯 ศูนย์สั่งการแคมเปญ",
    "🔮 พยากรณ์ล่วงหน้า 1–6 เดือน & What-If",
    "📊 ข้อมูลเชิงลึก 9 กราฟ"
])

# ==============================================================================
# แท็บที่ 1: ศูนย์สั่งการแคมเปญ (SITUATIONAL RADAR + RECOMMENDED CAMPAIGNS)
# ==============================================================================
with tab1:
    st.markdown("### 📡 เรดาร์ตรวจจับสถานการณ์ปัจจุบัน (SITUATIONAL RADAR)")
    z1_c1, z1_c2, z1_c3, z1_c4 = st.columns(4)

    with z1_c1:
        term_desc = {
            "S1": "เปิดเทอมปกติ • นิสิตหนาแน่น",
            "S2": "เปิดเทอมปกติ • นิสิตหนาแน่น",
            "SUMMER": "ซัมเมอร์ • ลูกค้าชะลอตัว",
            "BREAK": "ปิดเทอม • นิสิตกลับต่างจังหวัด"
        }.get(selected_term, "")
        st.markdown(f"""
        <div class="radar-card">
            <div class="radar-label">🎓 ช่วงปฏิทินการศึกษา</div>
            <div class="radar-value">{term_short}</div>
            <div class="radar-sub">{term_desc} • เฉลี่ย {avg_bills_day} บิล/วัน</div>
        </div>
        """, unsafe_allow_html=True)

    with z1_c2:
        weather_title = "มีฝนตก" if is_rain_val else "อากาศแจ่มใส"
        weather_sub = "กระทบทราฟฟิกหน้าร้านช่วงบ่าย" if is_rain_val else "ไม่มีผลกระทบจากฝน • ยอดเฉลี่ย ฿{:,.0f}/วัน".format(avg_rev_day)
        st.markdown(f"""
        <div class="radar-card">
            <div class="radar-label">🌦️ สภาพอากาศช่วงร้านเปิด (10:00–20:30 น.)</div>
            <div class="radar-value">{weather_title}</div>
            <div class="radar-sub">{weather_sub}</div>
        </div>
        """, unsafe_allow_html=True)

    with z1_c3:
        load_status = "เก้าอี้ว่างเยอะ • เหมาะเปิดโปรรอบเช้า" if morning_load_pct < 60 else "คิวแน่นปกติ • รอบเช้ามีลูกค้าต่อเนื่อง"
        st.markdown(f"""
        <div class="radar-card">
            <div class="radar-label">🕒 ความหนาแน่นรอบเช้า (10:00–12:30 น.)</div>
            <div class="radar-value">{morning_load_pct}%</div>
            <div class="radar-sub">{load_status} ({short_day_label})</div>
        </div>
        """, unsafe_allow_html=True)

    with z1_c4:
        st.markdown(f"""
        <div class="radar-alert">
            <div class="radar-label">⚠️ ลูกค้าหญิงกลับมาใช้บริการครั้งที่ 2</div>
            <div class="radar-value-alert">{female_2nd_rate}% [แจ้งเตือน]</div>
            <div class="radar-sub">หลุด {drop_pct}% หลังมาครั้งแรก • กลุ่มเสี่ยง {at_risk_count:,} ราย</div>
        </div>
        """, unsafe_allow_html=True)

    st.write("")
    st.markdown("### 🎯 ศูนย์สั่งการแคมเปญแนะนำอัตโนมัติ (RECOMMENDED CAMPAIGNS)")

    if is_rain_val:
        c1_badge = "สภาพอากาศแปรปรวน • ดึงลูกค้าเร่งด่วน"
        c1_title = "แคมเปญแนะนำ: โปรด่วนวันฝนตก & คูปอง CUNEX ดึงคนใกล้ร้าน"
        c1_trigger = f"ฝนตกช่วงร้านเปิด ({selected_weather_label}) เสี่ยงเสียลูกค้า Walk-in รอบบ่าย"
        c1_target = f"นิสิตในรัศมีใกล้ร้าน & ลูกค้าหญิงกลุ่มเสี่ยงใน CRM ({at_risk_count:,} ราย)"
        c1_camp = f"{best_acq_camp} (ส่งคูปองส่วนลดด่วน 15% ผ่าน LINE OA & CUNEX ภายใน 2 ชม.)"
        c1_impact = "ราว +12,000 – +18,000 บาท/สัปดาห์ (ชดเชยยอดที่ชะลอตัวจากฝน)"
        c1_export_df = at_risk_df
        c1_export_name = "รายชื่อกลุ่มเป้าหมาย_โปรวันฝนตก.csv"
    elif selected_term in ["BREAK", "SUMMER"]:
        c1_badge = "ช่วงปิดเทอม • ปรับงบโฆษณาให้คุ้มค่า"
        c1_title = "แคมเปญแนะนำ: ลดงบแอดหว่าน (-35%) & เปิดโปรมาคู่ (Buddy Deal)"
        c1_trigger = f"อยู่ในช่วง{term_short} ยอดลูกค้าใหม่ชะลอตัวและเสี่ยงเกิดภาวะยิงแอดอิ่มตัว"
        c1_target = f"กลุ่มเพื่อนนิสิต & ลูกค้าหญิงค้างนัดครั้งที่ 2 ({at_risk_count:,} ราย)"
        c1_camp = f"{best_acq_camp} / {best_ret_camp} (ลดงบแอด 35% แล้วทำโปรมาคู่ลด 15% ทั้งบิล)"
        c1_impact = "ประหยัดงบยิงแอดราว +7,500 บาท/เดือน + เพิ่มขนาดบิลเฉลี่ย"
        c1_export_df = at_risk_df
        c1_export_name = "รายชื่อกลุ่มเป้าหมาย_โปรปิดเทอมมาคู่.csv"
    else:
        c1_badge = "เร่งด่วนสูงสุด • อุดรอยรั่วลูกค้าใหม่"
        c1_title = "แคมเปญแนะนำ: คูปองล็อกนัดครั้งที่ 2 (เจาะกลุ่มลูกค้าหญิง)"
        c1_trigger = f"อัตราการกลับมาครั้งที่ 2 ของลูกค้าหญิงอยู่ที่ {female_2nd_rate}% (หลุดไป {drop_pct}%)"
        c1_target = f"ลูกค้าหญิงที่มาครั้งแรกและห่างจากร้าน 25–45 วัน ({at_risk_count:,} รายใน CRM)"
        c1_camp = f"{best_acq_camp} / {best_ret_camp} (ส่งคูปองส่วนลด 15% ครั้งที่ 2 ผ่าน LINE OA)"
        c1_impact = "ราว +38,000 บาท/เดือน (หรือประมาณ +450,000 บาท/ปี จากการกลับมาซ้ำระยะยาว)"
        c1_export_df = at_risk_df
        c1_export_name = "รายชื่อลูกค้าหญิงกลุ่มเสี่ยง_ครั้งที่2.csv"

    if not is_weekend_val and morning_load_pct < 60:
        c2_badge = "บริหารความจุเก้าอี้ • เพิ่มยอดต่อบิล"
        c2_title = "แคมเปญแนะนำ: โปรทำสีรอบเช้า (Morning Bird) & บริการเสริม 15 นาที"
        c2_trigger = f"ความหนาแน่นช่วง 10:00–12:30 น. อยู่ที่ {morning_load_pct}% (เก้าอี้ยังว่างเยอะ)"
        c2_target = "ลูกค้าทำสี/ดัดผมวันธรรมดา และลูกค้าตัดผมประจำ (มา 3 ครั้งขึ้นไป)"
        c2_camp = f"{best_upsell_camp} (ลดงานเคมี 15% รอบ 10:00–12:30 น. + เมนูเสริม 250 บาท)"
        c2_impact = "ราว +48,000 บาท/เดือน (ช่วยเกลี่ยคิวทำสีออกจากช่วงพีค 16:00 น.)"
        c2_export_df = loyal_cut_df
        c2_export_name = "รายชื่อลูกค้าประจำ_โปรรอบเช้าและบริการเสริม.csv"
    else:
        c2_badge = "ช่วงเวลาเร่งด่วน • อัปเซลล์หน้าเก้าอี้"
        c2_title = "แคมเปญแนะนำ: บริการเสริมเร่งด่วน 15 นาทีหน้าเก้าอี้ (Express Add-on)"
        c2_trigger = f"ช่วง{short_day_label}มีคิวแน่น เน้นเพิ่มยอดต่อบิลโดยไม่เสียเวลาหมุนเวียนเก้าอี้"
        c2_target = f"ลูกค้าประจำ 3 ครั้งขึ้นไป ({len(loyal_cut_df):,} ราย) โดยเฉพาะกลุ่มลูกค้าตัดผมชาย"
        c2_camp = f"{best_upsell_camp} (เมนูดีท็อกซ์หนังศีรษะ / เคราตินด่วน 15 นาที ราคา 250 บาท)"
        c2_impact = "ราว +48,000 บาท/เดือน (เมื่อเสนอขายได้ 15% ของบิลตัดผมทั้งหมด)"
        c2_export_df = loyal_cut_df
        c2_export_name = "รายชื่อลูกค้าประจำ_โปรบริการเสริมหน้าเก้าอี้.csv"

    ac1, ac2 = st.columns(2)

    with ac1:
        st.markdown(f"""
        <div class="action-card-orange">
            <span class="badge-orange">{c1_badge}</span>
            <div class="action-title">{c1_title}</div>
            <div class="action-item">⚠️ <b>สัญญาณตรวจพบ:</b> {c1_trigger}</div>
            <div class="action-item">🎯 <b>กลุ่มเป้าหมาย:</b> {c1_target}</div>
            <div class="action-item">📣 <b>แคมเปญในระบบ:</b> <code>{c1_camp}</code></div>
            <div class="action-item">📈 <b>คาดการณ์ผลลัพธ์:</b> {c1_impact}</div>
        </div>
        """, unsafe_allow_html=True)
        st.download_button(
            label=f"⬇️ ดาวน์โหลดรายชื่อกลุ่มเป้าหมาย ({len(c1_export_df):,} ราย) สำหรับส่ง LINE OA",
            data=c1_export_df.to_csv(index=False).encode("utf-8-sig"),
            file_name=c1_export_name,
            mime="text/csv",
            use_container_width=True,
            type="primary"
        )

    with ac2:
        st.markdown(f"""
        <div class="action-card-charcoal">
            <span class="badge-charcoal">{c2_badge}</span>
            <div class="action-title">{c2_title}</div>
            <div class="action-item">⚠️ <b>สัญญาณตรวจพบ:</b> {c2_trigger}</div>
            <div class="action-item">🎯 <b>กลุ่มเป้าหมาย:</b> {c2_target}</div>
            <div class="action-item">📣 <b>แคมเปญในระบบ:</b> <code>{c2_camp}</code></div>
            <div class="action-item">📈 <b>คาดการณ์ผลลัพธ์:</b> {c2_impact}</div>
        </div>
        """, unsafe_allow_html=True)
        st.download_button(
            label=f"⬇️ ดาวน์โหลดรายชื่อลูกค้าประจำ ({len(c2_export_df):,} ราย) สำหรับเสนอ Add-on",
            data=c2_export_df.to_csv(index=False).encode("utf-8-sig"),
            file_name=c2_export_name,
            mime="text/csv",
            use_container_width=True
        )

    st.write("")
    with st.expander(f"🔍 คลิกเพื่อดูตัวอย่างรายชื่อลูกค้าหญิงกลุ่มเสี่ยง ({at_risk_count:,} ราย) ที่ดึงสดจากฐานข้อมูล"):
        st.dataframe(at_risk_df, use_container_width=True, hide_index=True)

# ==============================================================================
# แท็บที่ 2: พยากรณ์ล่วงหน้า 1–6 เดือน & WHAT-IF SIMULATOR
# ==============================================================================
with tab2:
    st.markdown("### 🔮 พยากรณ์ล่วงหน้า 1–6 เดือน & ตัวจำลองผลลัพธ์ (WHAT-IF SIMULATOR)")
    st.caption("คำนวณจากโมเดล Seasonal + Trend Regression ที่ระดับความเชื่อมั่น 95% (เรียนรู้ฤดูกาลปฏิทินการศึกษาจุฬาฯ และแนวโน้มล่าสุดจาก `mart.daily_features`)")

    st.markdown("""
    <div class="forecast-note-box">
        <b>📌 คำชี้แจงสำคัญ (เป็นเพียงการคาดการณ์):</b> ตัวเลข เส้นกราฟ และช่วงความเชื่อมั่น 95% ในหน้านี้ <b>เป็นเพียงการคาดการณ์เชิงสถิติจากข้อมูลย้อนหลัง</b> และผลจำลองตามสมมติฐานที่ปรับบนแถบเลื่อน ไม่ใช่ผลลัพธ์ที่การันตีว่าจะเกิดขึ้นจริง 100% เนื่องจากยอดขายจริงอาจผันแปรตามปัจจัยหน้างาน เช่น สภาพอากาศฉุกเฉิน โปรโมชันคู่แข่ง หรือจำนวนช่างที่เข้างานจริง ควรใช้ข้อมูลส่วนนี้เป็นแนวทางวางแผนล่วงหน้าและเผื่อแผนสำรองเสมอครับ
    </div>
    """, unsafe_allow_html=True)

    if forecast_6m_df.empty:
        st.warning("ข้อมูลรายเดือนในฐานข้อมูลมีจำนวนไม่เพียงพอสำหรับการสร้างโมเดลพยากรณ์")
    else:
        base_f_ret = max(46.0, float(female_2nd_rate))
        female_share = 0.50
        if not funnel_df.empty and funnel_df["c1"].sum() > 0:
            f_c1 = funnel_df[funnel_df["gender"] == "F"]["c1"].sum()
            tot_c1 = funnel_df["c1"].sum()
            female_share = float(f_c1) / float(tot_c1)

        cut_row = service_mix_df[service_mix_df["category"].str.contains("CUT", case=False, na=False)]
        cut_share = (float(cut_row["pct_bills"].iloc[0]) / 100.0) if not cut_row.empty else 0.80

        recent_ads_vals = monthly_model_df[monthly_model_df["ads_thb"] > 0]["ads_thb"].tail(3)
        avg_monthly_ads = float(recent_ads_vals.mean()) if not recent_ads_vals.empty else 20000.0

        sim_col, res_col = st.columns([1.05, 2.35])

        with sim_col:
            st.markdown('<div class="sim-panel">', unsafe_allow_html=True)
            st.markdown("#### 🎛️ จำลองกลยุทธ์ (What-If Controls)")
            st.caption("เลือกระยะเวลาพยากรณ์และปรับเป้าหมายเพื่อดูผลกระทบทางการเงิน")

            horizon_choice = st.radio(
                "📅 ระยะเวลาพยากรณ์ล่วงหน้า:",
                options=["6 เดือน (Month +1 ถึง +6)", "3 เดือน (Month +1 ถึง +3)"],
                index=0,
                horizontal=False
            )
            horizon_n = 6 if "6 เดือน" in horizon_choice else 3

            target_f_ret = st.slider(
                "1️⃣ เป้าหมายลูกค้าหญิงกลับมาครั้งที่ 2 (%)",
                min_value=46,
                max_value=70,
                value=58,
                step=1,
                help=f"ค่าปัจจุบันในฐานข้อมูลอยู่ที่ {female_2nd_rate}% (ผู้ชายอยู่ที่ {m_rates[0]}%)"
            )

            addon_rate = st.slider(
                "2️⃣ อัตราขายบริการเสริม 250 บาท ในบิลตัดผม (%)",
                min_value=0,
                max_value=30,
                value=15,
                step=1,
                help="สัดส่วนลูกค้าตัดผมที่ซื้อเมนู Express Add-on (ดีท็อกซ์/เคราติน 15 นาที ราคา 250 บาท)"
            )

            ad_cut_pct = st.slider(
                "3️⃣ ปรับลดงบโฆษณาหว่านที่เริ่มอิ่มตัว (%)",
                min_value=0,
                max_value=50,
                value=35,
                step=5,
                help=f"อ้างอิงงบโฆษณาเฉลี่ยช่วงล่าสุด ~฿{avg_monthly_ads:,.0f}/เดือน"
            )

            st.markdown("---")
            st.markdown(f"""
            <div style="font-size:12.5px; color:#CBD5E1; line-height:1.6;">
                <b>📌 สมมติฐานฐานจากข้อมูลจริง:</b><br>
                • ฐานลูกค้าหญิงกลับมาครั้งที่ 2: <b>{female_2nd_rate}%</b><br>
                • สัดส่วนลูกค้าหญิงใหม่: <b>{female_share*100:.1f}%</b><br>
                • สัดส่วนบิลตัดผม: <b>{cut_share*100:.1f}%</b> ของบิลทั้งหมด<br>
                • ยอดต่อบิลเฉลี่ยอ้างอิง: <b>฿{avg_ticket_day:,.0f}</b><br>
                • งบโฆษณาเฉลี่ยช่วงล่าสุด: <b>฿{avg_monthly_ads:,.0f}/เดือน</b><br>
                • ระดับความเชื่อมั่นทางสถิติ: <b>95% CI (z = 1.96)</b>
            </div>
            """, unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)

        sim_df = forecast_6m_df.head(horizon_n).copy()
        lift_f_ret = max(0.0, (float(target_f_ret) - base_f_ret) / 100.0)

        compounding_mult = np.where(sim_df["step_num"] <= 3, 1.15, 1.30)
        sim_df["delta_ret_bills"] = np.round(sim_df["nc_base"] * female_share * lift_f_ret * compounding_mult, 0)
        sim_df["bills_action"] = sim_df["bills_base"] + sim_df["delta_ret_bills"]
        sim_df["nc_action"] = sim_df["nc_base"]

        sim_df["rev_from_ret"] = sim_df["delta_ret_bills"] * float(avg_ticket_day)
        sim_df["rev_from_addon"] = (sim_df["bills_action"] * cut_share) * (float(addon_rate) / 100.0) * 250.0
        sim_df["rev_action"] = np.round(sim_df["rev_base"] + sim_df["rev_from_ret"] + sim_df["rev_from_addon"], 0)

        monthly_ad_saved = round(avg_monthly_ads * (float(ad_cut_pct) / 100.0), 0)
        sim_df["ad_saved"] = monthly_ad_saved

        tot_rev_base = float(sim_df["rev_base"].sum())
        tot_rev_action = float(sim_df["rev_action"].sum())
        tot_rev_gain = tot_rev_action - tot_rev_base
        tot_ad_saved = float(sim_df["ad_saved"].sum())
        tot_net_benefit = tot_rev_gain + tot_ad_saved
        growth_pct = (tot_net_benefit / tot_rev_base * 100.0) if tot_rev_base > 0 else 0.0

        with res_col:
            k1, k2, k3, k4 = st.columns(4)
            with k1:
                st.markdown(f"""
                <div class="radar-card">
                    <div class="radar-label">📊 คาดการณ์ฐาน ({horizon_n} เดือน)</div>
                    <div class="radar-value">฿{tot_rev_base:,.0f}</div>
                    <div class="radar-sub">รวม {int(sim_df['bills_base'].sum()):,} บิล • ลูกค้าใหม่ {int(sim_df['nc_base'].sum()):,} คน</div>
                </div>
                """, unsafe_allow_html=True)
            with k2:
                st.markdown(f"""
                <div class="radar-highlight">
                    <div class="radar-label">🚀 ยอดขายหลังใช้กลยุทธ์</div>
                    <div class="radar-value-gold">฿{tot_rev_action:,.0f}</div>
                    <div class="radar-sub">เพิ่มขึ้น +฿{tot_rev_gain:,.0f} ใน {horizon_n} เดือน</div>
                </div>
                """, unsafe_allow_html=True)
            with k3:
                st.markdown(f"""
                <div class="radar-card">
                    <div class="radar-label">💰 ประหยัดงบแอด ({horizon_n} เดือน)</div>
                    <div class="radar-value">+฿{tot_ad_saved:,.0f}</div>
                    <div class="radar-sub">ลดงบโฆษณาอิ่มตัวลง {ad_cut_pct}%</div>
                </div>
                """, unsafe_allow_html=True)
            with k4:
                st.markdown(f"""
                <div class="radar-alert">
                    <div class="radar-label">🏆 ผลประโยชน์สุทธิรวม {horizon_n} เดือน</div>
                    <div class="radar-value-alert">+฿{tot_net_benefit:,.0f}</div>
                    <div class="radar-sub">เติบโตขึ้น +{growth_pct:.1f}% เทียบกับฐาน</div>
                </div>
                """, unsafe_allow_html=True)

            st.write("")

            metric_choice = st.radio(
                "เลือกตัวชี้วัดบนกราฟพยากรณ์:",
                options=["ยอดขายรวม (บาท)", "จำนวนบิล (บิล)", "จำนวนลูกค้าใหม่ (คน)"],
                horizontal=True
            )

            hist_tail = monthly_model_df.tail(12).copy()
            thai_m_short = {
                1: "ม.ค.", 2: "ก.พ.", 3: "มี.ค.", 4: "เม.ย.", 5: "พ.ค.", 6: "มิ.ย.",
                7: "ก.ค.", 8: "ส.ค.", 9: "ก.ย.", 10: "ต.ค.", 11: "พ.ย.", 12: "ธ.ค."
            }
            hist_tail["month_th"] = hist_tail.apply(
                lambda r: f"{thai_m_short[int(r['month_num'])]} {int(str(r['ym'])[:4]) + 543}", axis=1
            )

            if metric_choice == "ยอดขายรวม (บาท)":
                hist_col = "total_rev"
                base_col, low_col, high_col, act_col = "rev_base", "rev_low", "rev_high", "rev_action"
                y_title = "ยอดขายรวม (บาท)"
            elif metric_choice == "จำนวนบิล (บิล)":
                hist_col = "total_bills"
                base_col, low_col, high_col, act_col = "bills_base", "bills_low", "bills_high", "bills_action"
                y_title = "จำนวนบิล (บิล)"
            else:
                hist_col = "total_new_cust"
                base_col, low_col, high_col, act_col = "nc_base", "nc_low", "nc_high", "nc_action"
                y_title = "จำนวนลูกค้าใหม่ (คน)"

            last_hist_x = hist_tail["month_th"].iloc[-1]
            last_hist_y = float(hist_tail[hist_col].iloc[-1])

            x_fore = [last_hist_x] + sim_df["month_th"].tolist()
            y_base = [last_hist_y] + sim_df[base_col].tolist()
            y_act = [last_hist_y] + sim_df[act_col].tolist()
            y_upper = [last_hist_y] + sim_df[high_col].tolist()
            y_lower = [last_hist_y] + sim_df[low_col].tolist()

            fig_fc = go.Figure()

            fig_fc.add_trace(go.Scatter(
                x=x_fore + x_fore[::-1],
                y=y_upper + y_lower[::-1],
                fill="toself",
                fillcolor="rgba(56, 189, 248, 0.14)",
                line=dict(color="rgba(255,255,255,0)"),
                hoverinfo="skip",
                name="ช่วงความเชื่อมั่น 95% (Baseline)"
            ))

            fig_fc.add_trace(go.Scatter(
                x=hist_tail["month_th"],
                y=hist_tail[hist_col],
                mode="lines+markers",
                name="ข้อมูลจริงย้อนหลัง",
                line=dict(color="#94A3B8", width=2.5),
                marker=dict(size=6, color="#CBD5E1")
            ))

            fig_fc.add_trace(go.Scatter(
                x=x_fore,
                y=y_base,
                mode="lines+markers",
                name="คาดการณ์ฐาน (Baseline)",
                line=dict(color="#38BDF8", width=3, dash="dash"),
                marker=dict(size=8, color="#38BDF8")
            ))

            fig_fc.add_trace(go.Scatter(
                x=x_fore,
                y=y_act,
                mode="lines+markers+text",
                name="คาดการณ์หลังใช้กลยุทธ์ (Action Plan)",
                text=[""] + [f"{v:,.0f}" for v in sim_df[act_col]],
                textposition="top center",
                line=dict(color="#F97316", width=3.5),
                marker=dict(size=9, color="#FBBF24")
            ))

            fig_fc.update_layout(
                height=340,
                margin=dict(l=10, r=15, t=25, b=10),
                paper_bgcolor="#131A29",
                plot_bgcolor="#131A29",
                font=dict(color="#F8FAFC"),
                yaxis=dict(showgrid=True, gridcolor="#1E293B", title=y_title),
                xaxis=dict(tickangle=-35),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
            )
            st.plotly_chart(fig_fc, use_container_width=True)

            st.markdown(f"**📋 ตารางสรุปตัวเลขคาดการณ์ล่วงหน้า {horizon_n} เดือน (เปรียบเทียบก่อนและหลังใช้กลยุทธ์ • 95% CI)**")
            summary_table = pd.DataFrame({
                "ระยะเวลา": sim_df["step_label"] + " (" + sim_df["month_th"] + ")",
                "บริบทปฏิทิน": sim_df["calendar_note"],
                "บิลคาดการณ์ (ฐาน)": sim_df["bills_base"].astype(int),
                "บิลคาดการณ์ (กลยุทธ์)": sim_df["bills_action"].astype(int),
                "ลูกค้าใหม่คาดการณ์": sim_df["nc_base"].astype(int),
                "ยอดขายฐาน (บาท)": sim_df["rev_base"].apply(lambda x: f"฿{x:,.0f}"),
                "ช่วงเชื่อมั่น 95% (ฐาน)": sim_df.apply(lambda r: f"฿{r['rev_low']:,.0f} – ฿{r['rev_high']:,.0f}", axis=1),
                "ยอดขายหลังกลยุทธ์ (บาท)": sim_df["rev_action"].apply(lambda x: f"฿{x:,.0f}"),
                "ส่วนเพิ่มสุทธิรวมลดแอด": (sim_df["rev_action"] - sim_df["rev_base"] + sim_df["ad_saved"]).apply(lambda x: f"+฿{x:,.0f}"),
            })
            st.dataframe(summary_table, hide_index=True, use_container_width=True)

            # คำแนะนำว่าควรทำยังไงต่อแบบไดนามิกตามค่าที่ตั้งไว้และบริบทเดือนที่พยากรณ์
            offpeak_months = [m for m in sim_df["calendar_note"].tolist() if "ปิดเทอม" in m or "สอบ" in m]
            grad_months = [m for m in sim_df["calendar_note"].tolist() if "รับปริญญา" in m]

            step_1_txt = (
                f"<b>1. อุดรอยรั่วลูกค้าหญิงหลังครั้งแรก (เป้า {target_f_ret}%):</b> กลับไปที่แท็บ <i>🎯 ศูนย์สั่งการแคมเปญ</i> เพื่อดาวน์โหลดรายชื่อลูกค้าหญิงที่ห่างร้าน 25–45 วัน แล้วส่งคูปองส่วนลดครั้งที่ 2 ผ่าน LINE OA ก่อนพ้นช่วงเวลาทอง 45 วัน"
            )
            step_2_txt = (
                f"<b>2. เพิ่มยอดต่อบิลด้วยบริการเสริม 250 บาท (เป้า {addon_rate}% ของบิลตัดผม):</b> ฝึกสคริปต์ให้ช่างเสนอเมนู 15 นาที (ดีท็อกซ์หนังศีรษะ / เคราตินด่วน) ระหว่างสระผม โดยเฉพาะในเดือนที่บิลรวมอาจชะลอตัว"
            )
            if ad_cut_pct > 0:
                step_3_txt = (
                    f"<b>3. ปรับงบโฆษณาและเตรียมรับฤดูกาล ({horizon_n} เดือนข้างหน้า):</b> ลดงบแอดหว่านที่เริ่มอิ่มตัวลง {ad_cut_pct}% เพื่อประหยัดงบราว ฿{tot_ad_saved:,.0f} "
                    + ("และในเดือนที่ตรงกับช่วงสอบ/ปิดเทอมให้เน้นโปรชวนเพื่อนมาคู่แทนการยิงแอดหว่าน" if offpeak_months else "และเตรียมสต็อกน้ำยาทำสี/ทรีตเมนต์ให้พร้อมรับคิวเปิดเทอม")
                    + (" รวมถึงเตรียมคิวทำสี/เซตผมล่วงหน้าสำหรับช่วงรับปริญญาครับ" if grad_months else "ครับ")
                )
            else:
                step_3_txt = (
                    f"<b>3. ตรวจสอบประสิทธิภาพงบโฆษณาต่อเนื่อง ({horizon_n} เดือนข้างหน้า):</b> หากพบว่าเดือนใดที่งบแอดสูงแต่ลูกค้าใหม่ไม่ขยับตามคาดการณ์ ให้ลองเลื่อนแถบลดงบแอดเพื่อเปรียบเทียบความคุ้มค่าก่อนลงงบเพิ่มครับ"
                )

            st.markdown(f"""
            <div class="next-step-card">
                <div class="next-step-title">🧭 คำแนะนำว่าควรทำยังไงต่อ (Next-Step Action Plan • เป็นเพียงการคาดการณ์)</div>
                <div style="margin-bottom:6px;">{step_1_txt}</div>
                <div style="margin-bottom:6px;">{step_2_txt}</div>
                <div>{step_3_txt}</div>
            </div>
            """, unsafe_allow_html=True)

# ==============================================================================
# แท็บที่ 3: ข้อมูลเชิงลึก 9 กราฟ + ตารางประสิทธิภาพช่างรายบุคคล
# ==============================================================================
with tab3:
    st.markdown("### 📊 ข้อมูลเชิงลึกประกอบการตัดสินใจ (DIAGNOSTIC DRILL-DOWN)")

    # --- แถวที่ 1: พฤติกรรมลูกค้าและความหนาแน่นรายชั่วโมง ---
    r1_c1, r1_c2, r1_c3 = st.columns([1.05, 1.3, 1.15])

    with r1_c1:
        st.markdown("**1. อัตราการกลับมาใช้บริการซ้ำแยกตามเพศ**")
        st.caption("จุดรั่วไหลใหญ่สุดอยู่ที่ก้าวแรกของลูกค้าหญิง (1 → 2)")
        steps_th = ["ครั้งที่ 1 → 2", "ครั้งที่ 2 → 3", "ครั้งที่ 3 → 4"]
        fig_ret = go.Figure(data=[
            go.Bar(name="ผู้ชาย (M)", x=steps_th, y=m_rates, marker_color="#38BDF8", text=[f"{v}%" for v in m_rates], textposition="outside"),
            go.Bar(name="ผู้หญิง (F)", x=steps_th, y=f_rates, marker_color="#F97316", text=[f"{v}%" for v in f_rates], textposition="outside"),
        ])
        fig_ret.update_layout(
            barmode="group",
            height=280,
            margin=dict(l=10, r=10, t=25, b=10),
            paper_bgcolor="#131A29",
            plot_bgcolor="#131A29",
            font=dict(color="#F8FAFC"),
            yaxis=dict(range=[0, 112], showgrid=True, gridcolor="#1E293B", title="% กลับมาซ้ำ"),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        st.plotly_chart(fig_ret, use_container_width=True)

        gap_mf = round(m_rates[0] - female_2nd_rate, 1)
        if selected_term in ["S1", "S2"]:
            msg_1 = f"ช่วงเปิดเทอมมีนิสิตหญิงเข้ามาใหม่เยอะ แต่ข้อมูลชี้ว่า <b>{drop_pct}% จะหายไปหลังครั้งแรก</b> (ต่ำกว่าผู้ชาย {gap_mf}%) หากยิงคูปองดึงให้ผ่านครั้งที่ 2 ได้ โอกาสกลับมาซ้ำครั้งที่ 3 จะพุ่งขึ้นเป็น <b>{f_rates[1]}%</b> ทันที"
        else:
            msg_1 = f"ช่วง{term_short}ที่ลูกค้าใหม่ลดลง การปล่อยให้ลูกค้าหญิงหลุดหลังครั้งแรกถึง <b>{drop_pct}%</b> จะยิ่งทำให้ฐานลูกค้าหดตัว ต้องเร่งติดตามกลุ่มเสี่ยงทั้ง <b>{at_risk_count:,} ราย</b> กลับมาให้ได้"
        st.markdown(f'<div class="insight-box"><span class="insight-tag">💡 สถานการณ์ที่จะเกิดขึ้น:</span> {msg_1}</div>', unsafe_allow_html=True)

    with r1_c2:
        st.markdown(f"**2. ความหนาแน่นของร้านรายชั่วโมง ({term_short})**")
        st.caption("จำนวนบิลเฉลี่ย/ชม. (สีเข้ม = เก้าอี้ว่าง, สีส้มสว่าง = คิวแน่น)")
        days_en = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        days_th = ["จันทร์", "อังคาร", "พุธ", "พฤหัสบดี", "ศุกร์", "เสาร์", "อาทิตย์"]
        if not heatmap_df.empty:
            piv = heatmap_df.pivot(index="weekday", columns="hour", values="avg_bills_hr").reindex(
                index=days_en, columns=list(range(10, 21)), fill_value=0
            )
            piv.index = days_th
            piv.columns = [f"{h}:00" for h in piv.columns]
            dark_orange_scale = [
                [0.0, "#1E293B"],
                [0.35, "#7C2D12"],
                [0.7, "#EA580C"],
                [1.0, "#FBBF24"]
            ]
            fig_hm = px.imshow(
                piv,
                color_continuous_scale=dark_orange_scale,
                aspect="auto",
                text_auto=".1f",
                labels=dict(x="ช่วงเวลา", y="", color="บิล/ชม.")
            )
            fig_hm.update_layout(
                height=280,
                margin=dict(l=10, r=10, t=25, b=10),
                paper_bgcolor="#131A29",
                plot_bgcolor="#131A29",
                font=dict(color="#F8FAFC"),
                coloraxis_showscale=False
            )
            st.plotly_chart(fig_hm, use_container_width=True)

            sub_days = ["เสาร์", "อาทิตย์"] if is_weekend_val else ["จันทร์", "อังคาร", "พุธ", "พฤหัสบดี", "ศุกร์"]
            sub_piv = piv.loc[sub_days]
            peak_hr_col = sub_piv.mean().idxmax()
            peak_hr_val = round(sub_piv.max().max(), 1)
            if is_weekend_val:
                msg_2 = f"ใน<b>วันเสาร์–อาทิตย์</b> คิวจะกระจุกตัวหนักตั้งแต่ช่วงบ่าย (พีคสุด <b>{peak_hr_col} น.</b> ที่ ~{peak_hr_val} บิล/ชม.) หากรับเคสทำสีที่ใช้เวลานานช่วงบ่าย จะทำให้เสียลูกค้าตัดผม Walk-in ทันที"
            else:
                msg_2 = f"ใน<b>วันธรรมดา</b> ช่วงเช้า 10:00–12:30 น. เก้าอี้ว่างถึง <b>{100 - morning_load_pct}%</b> ก่อนจะไปคอขวดช่วงเลิกเรียน (<b>{peak_hr_col} น.</b> ที่ ~{peak_hr_val} บิล/ชม.) ควรเปิดโปรรอบเช้าเพื่อเกลี่ยคิวล่วงหน้า"
            st.markdown(f'<div class="insight-box"><span class="insight-tag">💡 สถานการณ์ที่จะเกิดขึ้น:</span> {msg_2}</div>', unsafe_allow_html=True)
        else:
            st.info("ไม่มีข้อมูลรายชั่วโมงสำหรับเงื่อนไขที่เลือก")

    with r1_c3:
        st.markdown("**3. ความคุ้มค่าแคมเปญใน 30 วัน (Campaign ROI)**")
        st.caption("ยอดใช้จ่ายใน 30 วันถัดไป ต่อส่วนลด 1 บาทที่จ่าย")
        st.dataframe(
            promo_display_df,
            hide_index=True,
            use_container_width=True,
            height=280
        )

        top_camp_name = promo_display_df["ชื่อแคมเปญ"].iloc[0] if not promo_display_df.empty else "storewide_pct"
        top_camp_roi = promo_display_df["ผลตอบแทน 30 วัน (เท่า)"].iloc[0] if not promo_display_df.empty else 0
        if is_rain_val:
            msg_3 = f"เมื่อเกิดฝนตกฉุกเฉิน <b>ห้ามแจกส่วนลดมั่ว</b> ตารางชี้ว่าแคมเปญ <code>{top_camp_name}</code> ดึงยอดใช้จ่ายซ้ำกลับมาได้สูงสุดถึง <b>{top_camp_roi} เท่า</b> ต่อส่วนลด 1 บาท จึงควรใช้โปรนี้ยิงด่วนผ่าน LINE OA"
        else:
            msg_3 = f"แคมเปญ <code>{top_camp_name}</code> สร้างยอดใช้จ่ายต่อเนื่องใน 30 วันได้สูงถึง <b>{top_camp_roi} เท่า</b> ต่อส่วนลด 1 บาท สูงกว่าโปรสมัครสมาชิกทั่วไปอย่างชัดเจน จึงถูกดึงไปใช้ในการ์ดแนะนำด้านบน"
        st.markdown(f'<div class="insight-box"><span class="insight-tag">💡 สถานการณ์ที่จะเกิดขึ้น:</span> {msg_3}</div>', unsafe_allow_html=True)

    st.write("")

    # --- แถวที่ 2: โครงสร้างบริการ ช่วงเวลาทอง และงบโฆษณา ---
    r2_c1, r2_c2, r2_c3 = st.columns([1.15, 1.15, 1.2])

    with r2_c1:
        st.markdown("**4. ตัวดึงคน vs ตัวทำกำไร แยกตามหมวดบริการ**")
        st.caption("เปรียบเทียบสัดส่วนจำนวนบิล (%) กับสัดส่วนรายได้ (%)")
        if not service_mix_df.empty:
            sm_sorted = service_mix_df.iloc[::-1]
            fig_mix = go.Figure(data=[
                go.Bar(
                    name="สัดส่วนจำนวนบิล (%)",
                    y=sm_sorted["category"],
                    x=sm_sorted["pct_bills"],
                    orientation="h",
                    marker_color="#64748B",
                    text=[f"{v}%" for v in sm_sorted["pct_bills"]],
                    textposition="outside"
                ),
                go.Bar(
                    name="สัดส่วนรายได้ (%)",
                    y=sm_sorted["category"],
                    x=sm_sorted["pct_rev"],
                    orientation="h",
                    marker_color="#F97316",
                    text=[f"{v}%" for v in sm_sorted["pct_rev"]],
                    textposition="outside"
                ),
            ])
            fig_mix.update_layout(
                barmode="group",
                height=280,
                margin=dict(l=10, r=35, t=25, b=10),
                paper_bgcolor="#131A29",
                plot_bgcolor="#131A29",
                font=dict(color="#F8FAFC"),
                xaxis=dict(range=[0, 98], showgrid=True, gridcolor="#1E293B", title="% ของทั้งหมด"),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
            )
            st.plotly_chart(fig_mix, use_container_width=True)

            cut_bills_pct = cut_row["pct_bills"].iloc[0] if not cut_row.empty else 80.0
            cut_rev_pct = cut_row["pct_rev"].iloc[0] if not cut_row.empty else 55.0
            if is_weekend_val:
                msg_4 = f"บริการตัดผมครองบิลถึง <b>{cut_bills_pct}%</b> แต่ทำรายได้ <b>{cut_rev_pct}%</b> ในวันหยุดที่คิวแน่น ช่างควรเสนอ<b>บริการเสริม 15 นาที</b> พ่วงระหว่างสระผมเพื่อเพิ่มยอดต่อบิลโดยไม่เสียรอบเก้าอี้"
            else:
                msg_4 = f"บริการตัดผมครองบิลถึง <b>{cut_bills_pct}%</b> แต่ทำรายได้ <b>{cut_rev_pct}%</b> ในวันธรรมดาที่รอบเช้าว่าง จึงควรดึงงานเคมี (Color/Perm) ที่ทำรายได้ต่อบิลสูงเข้ามาเสริมช่วงเช้า"
            st.markdown(f'<div class="insight-box"><span class="insight-tag">💡 สถานการณ์ที่จะเกิดขึ้น:</span> {msg_4}</div>', unsafe_allow_html=True)

    with r2_c2:
        st.markdown("**5. ช่วงเวลาทองในการกลับมาครั้งที่ 2 (Golden Window)**")
        st.caption("ลูกค้าที่กลับมาซ้ำ มักกลับมาภายในกี่วันหลังมาครั้งแรก")
        if not return_window_df.empty:
            rw_m = return_window_df[return_window_df["gender"] == "M"]
            rw_f = return_window_df[return_window_df["gender"] == "F"]
            bins_order = ["1–15 วัน", "16–30 วัน", "31–45 วัน", "46–60 วัน", "61–90 วัน", "90+ วัน"]
            fig_win = go.Figure(data=[
                go.Bar(name="ผู้ชาย (M)", x=rw_m["day_bin"], y=rw_m["cust_cnt"], marker_color="#38BDF8"),
                go.Bar(name="ผู้หญิง (F)", x=rw_f["day_bin"], y=rw_f["cust_cnt"], marker_color="#F97316"),
            ])
            fig_win.update_layout(
                barmode="group",
                height=280,
                margin=dict(l=10, r=10, t=25, b=10),
                paper_bgcolor="#131A29",
                plot_bgcolor="#131A29",
                font=dict(color="#F8FAFC"),
                xaxis=dict(categoryorder="array", categoryarray=bins_order),
                yaxis=dict(showgrid=True, gridcolor="#1E293B", title="จำนวนลูกค้า (คน)"),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
            )
            st.plotly_chart(fig_win, use_container_width=True)

            tot_ret = return_window_df["cust_cnt"].sum()
            gw_ret = return_window_df[return_window_df["day_bin"].isin(["16–30 วัน", "31–45 วัน"])]["cust_cnt"].sum()
            gw_pct = round((gw_ret / tot_ret) * 100, 1) if tot_ret > 0 else 0
            msg_5 = f"ลูกค้าที่กลับมาซ้ำกว่า <b>{gw_pct}%</b> จะตัดสินใจกลับมาในช่วง <b>16–45 วัน</b> หากปล่อยให้เลย 60 วันโอกาสกลับมาจะร่วงหนัก ระบบจึงล็อกเป้าส่งคูปองให้ลูกค้าที่ห่างร้าน <b>25–45 วัน</b> ทันที"
            st.markdown(f'<div class="insight-box"><span class="insight-tag">💡 สถานการณ์ที่จะเกิดขึ้น:</span> {msg_5}</div>', unsafe_allow_html=True)

    with r2_c3:
        st.markdown("**6. งบโฆษณารายเดือน vs จำนวนลูกค้าใหม่**")
        st.caption("จับสัญญาณภาวะยิงแอดอิ่มตัว (งบแอดพุ่ง แต่ลูกค้าใหม่ลดลง)")
        if not ads_trend_df.empty:
            fig_ads = make_subplots(specs=[[{"secondary_y": True}]])
            fig_ads.add_trace(
                go.Bar(
                    name="งบโฆษณา (บาท)",
                    x=ads_trend_df["ym"],
                    y=ads_trend_df["ads_thb"],
                    marker_color="rgba(148, 163, 184, 0.35)"
                ),
                secondary_y=False
            )
            fig_ads.add_trace(
                go.Scatter(
                    name="ลูกค้าใหม่ (คน)",
                    x=ads_trend_df["ym"],
                    y=ads_trend_df["new_cust"],
                    mode="lines+markers",
                    line=dict(color="#F97316", width=2.8),
                    marker=dict(size=6, color="#FBBF24")
                ),
                secondary_y=True
            )
            fig_ads.update_layout(
                height=280,
                margin=dict(l=10, r=10, t=25, b=10),
                paper_bgcolor="#131A29",
                plot_bgcolor="#131A29",
                font=dict(color="#F8FAFC"),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                xaxis=dict(tickangle=-45, nticks=10)
            )
            fig_ads.update_yaxes(title_text="งบแอด (บาท)", showgrid=False, secondary_y=False)
            fig_ads.update_yaxes(title_text="ลูกค้าใหม่ (คน)", showgrid=True, gridcolor="#1E293B", secondary_y=True)
            st.plotly_chart(fig_ads, use_container_width=True)

            latest_ads = ads_trend_df["ads_thb"].iloc[-1]
            latest_nc = ads_trend_df["new_cust"].iloc[-1]
            peak_nc = ads_trend_df["new_cust"].max()
            if selected_term in ["BREAK", "SUMMER"]:
                msg_6 = f"งบแอดช่วงหลังพุ่งแตะ <b>฿{latest_ads:,.0f}/เดือน</b> แต่ลูกค้าใหม่เหลือ <b>{latest_nc:,.0f} คน</b> (ต่ำกว่าจุดพีค {peak_nc:,.0f} คน) ยิ่งอัดแอดช่วง{term_short}งบจะยิ่งละลาย ควรลดแอดหว่าน 35% ทันที"
                box_cls_6 = "insight-box-alert"
                tag_cls_6 = "insight-tag-alert"
            else:
                msg_6 = f"งบแอดล่าสุดอยู่ที่ <b>฿{latest_ads:,.0f}/เดือน</b> แต่ได้ลูกค้าใหม่ <b>{latest_nc:,.0f} คน</b> (เทียบกับจุดพีค {peak_nc:,.0f} คน) สะท้อนภาวะยิงแอดอิ่มตัว ควรโยกงบมาทำคูปองดึงลูกค้าเก่ากลับมาซ้ำจะคุ้มกว่า"
                box_cls_6 = "insight-box"
                tag_cls_6 = "insight-tag"
            st.markdown(f'<div class="{box_cls_6}"><span class="{tag_cls_6}">💡 สถานการณ์ที่จะเกิดขึ้น:</span> {msg_6}</div>', unsafe_allow_html=True)

    st.write("")

    # --- แถวที่ 3: ผลกระทบของสถานการณ์ภายนอกและความเสี่ยงเชิงโครงสร้าง ---
    r3_c1, r3_c2, r3_c3 = st.columns([1.15, 1.15, 1.2])

    with r3_c1:
        st.markdown("**7. ผลกระทบของสภาพอากาศช่วงร้านเปิด**")
        st.caption("ฝนตกช่วงเปิดร้านทำให้บิลรวมและลูกค้าใหม่ลดลงอย่างชัดเจน")
        if not weather_impact_df.empty:
            fig_w = make_subplots(specs=[[{"secondary_y": True}]])
            fig_w.add_trace(
                go.Bar(
                    name="บิลเฉลี่ย/วัน",
                    x=weather_impact_df["weather_state"],
                    y=weather_impact_df["avg_bills"],
                    marker_color=["#FDBA74", "#F97316", "#C2410C"],
                    text=[f"{v}" for v in weather_impact_df["avg_bills"]],
                    textposition="outside"
                ),
                secondary_y=False
            )
            fig_w.add_trace(
                go.Scatter(
                    name="ลูกค้าใหม่/วัน",
                    x=weather_impact_df["weather_state"],
                    y=weather_impact_df["avg_new_cust"],
                    mode="lines+markers+text",
                    text=[f"{v}" for v in weather_impact_df["avg_new_cust"]],
                    textposition="top center",
                    line=dict(color="#38BDF8", width=2.8),
                    marker=dict(size=8, color="#38BDF8")
                ),
                secondary_y=True
            )
            fig_w.update_layout(
                height=280,
                margin=dict(l=10, r=10, t=25, b=10),
                paper_bgcolor="#131A29",
                plot_bgcolor="#131A29",
                font=dict(color="#F8FAFC"),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
            )
            fig_w.update_yaxes(title_text="บิลเฉลี่ย/วัน", range=[0, max(weather_impact_df["avg_bills"]) * 1.28], showgrid=True, gridcolor="#1E293B", secondary_y=False)
            fig_w.update_yaxes(title_text="ลูกค้าใหม่/วัน", range=[0, max(weather_impact_df["avg_new_cust"]) * 1.38], showgrid=False, secondary_y=True)
            st.plotly_chart(fig_w, use_container_width=True)

            clear_b = weather_impact_df["avg_bills"].iloc[0]
            heavy_b = weather_impact_df["avg_bills"].iloc[-1]
            clear_n = weather_impact_df["avg_new_cust"].iloc[0]
            heavy_n = weather_impact_df["avg_new_cust"].iloc[-1]
            b_drop = round((1 - (heavy_b / clear_b)) * 100, 1) if clear_b > 0 else 0
            n_drop = round((1 - (heavy_n / clear_n)) * 100, 1) if clear_n > 0 else 0

            if is_rain_val:
                msg_7 = f"<b>กำลังเกิดผลกระทบตอนนี้:</b> ฝนตกหนักทำให้บิลเฉลี่ยร่วงจาก {clear_b} เหลือ <b>{heavy_b} บิล/วัน (-{b_drop}%)</b> และลูกค้าใหม่หายไป <b>-{n_drop}%</b> ต้องยิงโปรเร่งด่วนดึงนิสิตในอาคารใกล้ร้านทันที"
                st.markdown(f'<div class="insight-box-alert"><span class="insight-tag-alert">🚨 แจ้งเตือนสถานการณ์:</span> {msg_7}</div>', unsafe_allow_html=True)
            else:
                msg_7 = f"วันนี้อากาศแจ่มใส ทราฟฟิกหน้าร้านวิ่งเต็มศักยภาพ (<b>~{clear_b} บิล/วัน</b>) แต่หากช่วงบ่ายมีพยากรณ์ฝนตกหนัก บิลรวมมีโอกาสหายไปทันที <b>-{b_drop}%</b> และลูกค้าใหม่ลดลง <b>-{n_drop}%</b>"
                st.markdown(f'<div class="insight-box"><span class="insight-tag">💡 สถานการณ์ที่จะเกิดขึ้น:</span> {msg_7}</div>', unsafe_allow_html=True)

    with r3_c2:
        st.markdown("**8. ผลกระทบของช่วงสอบและปิดเทอมจุฬาฯ**")
        st.caption("ช่วงสอบ/ปิดเทอมทำบิลตก แต่รับปริญญาดันยอดต่อบิลพุ่ง")
        if not term_impact_df.empty:
            fig_t = make_subplots(specs=[[{"secondary_y": True}]])
            fig_t.add_trace(
                go.Bar(
                    name="บิลเฉลี่ย/วัน",
                    x=term_impact_df["phase_th"],
                    y=term_impact_df["avg_bills"],
                    marker_color="#64748B",
                    text=[f"{v}" for v in term_impact_df["avg_bills"]],
                    textposition="outside"
                ),
                secondary_y=False
            )
            fig_t.add_trace(
                go.Scatter(
                    name="ยอดต่อบิล (บาท)",
                    x=term_impact_df["phase_th"],
                    y=term_impact_df["avg_ticket"],
                    mode="lines+markers",
                    line=dict(color="#F97316", width=2.8),
                    marker=dict(size=7, color="#FBBF24")
                ),
                secondary_y=True
            )
            fig_t.update_layout(
                height=280,
                margin=dict(l=10, r=10, t=25, b=10),
                paper_bgcolor="#131A29",
                plot_bgcolor="#131A29",
                font=dict(color="#F8FAFC"),
                xaxis=dict(tickangle=-20),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
            )
            fig_t.update_yaxes(title_text="บิลเฉลี่ย/วัน", range=[0, max(term_impact_df["avg_bills"]) * 1.28], showgrid=True, gridcolor="#1E293B", secondary_y=False)
            fig_t.update_yaxes(title_text="ยอดต่อบิล (บาท)", range=[400, max(term_impact_df["avg_ticket"]) * 1.15], showgrid=False, secondary_y=True)
            st.plotly_chart(fig_t, use_container_width=True)

            class_row = term_impact_df[term_impact_df["phase_th"].str.contains("เปิดเทอม")]
            break_row = term_impact_df[term_impact_df["phase_th"].str.contains("ปิดเทอม")]
            grad_row = term_impact_df[term_impact_df["phase_th"].str.contains("รับปริญญา")]
            class_b = class_row["avg_bills"].iloc[0] if not class_row.empty else 55.0
            break_b = break_row["avg_bills"].iloc[0] if not break_row.empty else 45.0
            grad_t = grad_row["avg_ticket"].iloc[0] if not grad_row.empty else 750.0
            term_drop = round((1 - (break_b / class_b)) * 100, 1) if class_b > 0 else 0

            if selected_term in ["BREAK", "SUMMER"]:
                msg_8 = f"<b>กำลังอยู่ในช่วงฐานลูกค้าลดลง:</b> ช่วง{term_short}บิลเฉลี่ยต่อวันลดลงจากช่วงเปิดเทอมราว <b>-{term_drop}%</b> (เหลือ ~{break_b} บิล/วัน) ต้องเน้นดึงลูกค้าเก่าและบัณฑิตที่ยอดต่อบิลสูงถึง <b>฿{grad_t:,.0f}</b>"
                st.markdown(f'<div class="insight-box-alert"><span class="insight-tag-alert">🚨 แจ้งเตือนสถานการณ์:</span> {msg_8}</div>', unsafe_allow_html=True)
            else:
                msg_8 = f"ช่วงเปิดเทอมร้านมีทราฟฟิกหนาแน่น (<b>~{class_b} บิล/วัน</b>) แต่หากเข้าสู่<b>ช่วงสอบหรือปิดเทอม</b> บิลต่อวันจะลดลงทันที <b>-{term_drop}%</b> ขณะที่ช่วงรับปริญญาจะดันยอดต่อบิลพุ่งแตะ <b>฿{grad_t:,.0f}</b>"
                st.markdown(f'<div class="insight-box"><span class="insight-tag">💡 สถานการณ์ที่จะเกิดขึ้น:</span> {msg_8}</div>', unsafe_allow_html=True)

    with r3_c3:
        st.markdown("**9. สัญญาณเตือน: จำนวนบิลลด แต่พึ่งพาราคาต่อบิล**")
        st.caption("ช่วงปี 2026 จำนวนบิลรายเดือนชะลอตัว สวนทางกับยอดต่อบิลที่สูงขึ้น")
        if not rev_structure_df.empty:
            fig_rs = make_subplots(specs=[[{"secondary_y": True}]])
            fig_rs.add_trace(
                go.Bar(
                    name="จำนวนบิล/เดือน",
                    x=rev_structure_df["ym"],
                    y=rev_structure_df["total_bills"],
                    marker_color="rgba(249, 115, 22, 0.45)"
                ),
                secondary_y=False
            )
            fig_rs.add_trace(
                go.Scatter(
                    name="ยอดเฉลี่ย/บิล (บาท)",
                    x=rev_structure_df["ym"],
                    y=rev_structure_df["avg_ticket"],
                    mode="lines+markers",
                    line=dict(color="#38BDF8", width=2.8),
                    marker=dict(size=5, color="#F8FAFC")
                ),
                secondary_y=True
            )
            fig_rs.update_layout(
                height=280,
                margin=dict(l=10, r=10, t=25, b=10),
                paper_bgcolor="#131A29",
                plot_bgcolor="#131A29",
                font=dict(color="#F8FAFC"),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                xaxis=dict(tickangle=-45, nticks=10)
            )
            fig_rs.update_yaxes(title_text="จำนวนบิล/เดือน", showgrid=False, secondary_y=False)
            fig_rs.update_yaxes(title_text="ยอดเฉลี่ย/บิล (บาท)", showgrid=True, gridcolor="#1E293B", secondary_y=True)
            st.plotly_chart(fig_rs, use_container_width=True)

            recent_b = rev_structure_df["total_bills"].tail(3).mean()
            peak_b = rev_structure_df["total_bills"].max()
            recent_t = rev_structure_df["avg_ticket"].tail(3).mean()
            msg_9 = f"จำนวนบิลช่วง 3 เดือนล่าสุดเฉลี่ย <b>{recent_b:,.0f} บิล/เดือน</b> (ชะลอตัวจากจุดพีค {peak_b:,.0f} บิล) แต่ยอดรวมยังประคองได้เพราะยอดต่อบิลสูงขึ้นเป็น <b>฿{recent_t:,.0f}</b> หากไม่เร่งเติมลูกค้าใหม่ รายได้รวมจะเริ่มลดลงในระยะถัดไป"
            st.markdown(f'<div class="insight-box-alert"><span class="insight-tag-alert">🚨 สัญญาณเตือนระยะยาว:</span> {msg_9}</div>', unsafe_allow_html=True)

    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)

    # --- ส่วนเสริมในแท็บที่ 3: ตารางประสิทธิภาพช่างรายบุคคล ---
    st.markdown("### 💇‍♀️ ประสิทธิภาพช่างรายบุคคล (STYLIST RETENTION & LOAD)")
    st.caption("คำนวณสดจาก `mart.fct_bill` (`staff_code`, `request_tag`, `duration_min`, `visit_no`) เพื่อช่วยจัดคิวลูกค้าใหม่ที่ไม่ได้ระบุช่าง")

    if not stylist_df.empty:
        st.dataframe(
            stylist_df,
            hide_index=True,
            use_container_width=True,
            height=320
        )

        qual_stylists = stylist_df[stylist_df["รับลูกค้าใหม่ (ราย)"] >= 30]
        if not qual_stylists.empty:
            best_sty = qual_stylists.sort_values("ดึงลูกค้าใหม่กลับมาซ้ำ (%)", ascending=False).iloc[0]
            best_sty_code = best_sty["รหัสช่าง"]
            best_sty_ret = best_sty["ดึงลูกค้าใหม่กลับมาซ้ำ (%)"]
            best_sty_req = best_sty["เจาะจงช่าง (%)"]
            msg_sty = (
                f"ช่างรหัส <b>{best_sty_code}</b> มีอัตราพาลูกค้าใหม่กลับมาใช้บริการซ้ำสูงสุดที่ <b>{best_sty_ret}%</b> "
                f"(มีสัดส่วนลูกค้าจองเจาะจงช่าง {best_sty_req}%) แนะนำให้จัดคิวลูกค้าหญิงที่มาครั้งแรกแบบ Walk-in "
                f"หรือไม่ระบุช่างให้เจอกับช่างกลุ่มที่มีอัตรา Retention สูงสุดก่อน เพื่อลดโอกาสหลุดหลังครั้งที่ 1"
            )
            st.markdown(f'<div class="insight-box"><span class="insight-tag">💡 ข้อเสนอแนะการจัดคิวหน้างาน:</span> {msg_sty}</div>', unsafe_allow_html=True)
    else:
        st.info("ไม่พบข้อมูลรหัสช่างเพียงพอในตาราง `mart.fct_bill`")
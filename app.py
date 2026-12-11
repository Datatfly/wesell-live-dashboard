import os
from pathlib import Path
from datetime import date, timedelta

import pandas as pd
import plotly.express as px
import requests
import streamlit as st
from dotenv import load_dotenv

# Load local .env (used on your computer)
APP_DIR = Path(__file__).resolve().parent
load_dotenv(APP_DIR / ".env")

st.set_page_config(
    page_title="WeSell | تحليل الحملات",
    page_icon="📊",
    layout="wide"
)

# Read Streamlit Community Cloud Secrets when available.
# If Secrets are not configured (local run), fall back to the local .env.
try:
    cloud_base_url = st.secrets.get("WESELL_BASE_URL", "")
    cloud_token = st.secrets.get("WESELL_API_TOKEN", "")
except Exception:
    cloud_base_url = ""
    cloud_token = ""

BASE_URL = str(
    cloud_base_url or os.getenv(
        "WESELL_BASE_URL",
        "https://khaled22.wesell.world"
    )
).strip().rstrip("/")

TOKEN = str(
    cloud_token or os.getenv("WESELL_API_TOKEN", "")
).strip()

HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Accept": "application/json"
}
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;500;600;700;800&display=swap');
html,body,[class*="css"],[data-testid="stAppViewContainer"]{font-family:'Cairo',sans-serif!important}
.stApp{background:#F3F6FA;color:#183247}
.block-container{padding-top:1.4rem;max-width:1500px}
[data-testid="stSidebar"]{background:#102A43}
[data-testid="stSidebar"] *{color:#F4F7FB!important}
[data-testid="stMetric"]{background:white;border:1px solid #E3EAF1;padding:15px;border-radius:15px;box-shadow:0 3px 12px #102a430c;text-align:right}
[data-testid="stMetricLabel"]{color:#627D98!important}
[data-testid="stMetricValue"]{color:#183247!important;font-weight:800}
div.stButton>button{background:#167D9A;color:white;border:0;border-radius:10px;font-family:'Cairo';font-weight:700}
section[data-testid="stMain"]{direction:rtl}
</style>
""", unsafe_allow_html=True)

def api_get(path, params):
    try:
        r = requests.get(BASE_URL + path, headers=HEADERS, params=params, timeout=45)
        if r.status_code == 401:
            raise RuntimeError("401: راجع صحة وصلاحية Token.")
        if r.status_code == 403:
            raise RuntimeError("403: الحساب لا يملك صلاحية reports:read أو admin:read.")
        r.raise_for_status()
        return r.json()
    except requests.exceptions.Timeout:
        raise RuntimeError("انتهت مهلة الاتصال بـ WeSell.")
    except requests.exceptions.ConnectionError:
        raise RuntimeError("تعذر الاتصال بدومين WeSell. تحقق من الإنترنت والدومين.")
    except requests.exceptions.HTTPError as e:
        raise RuntimeError(f"خطأ HTTP: {e.response.status_code}")
    except ValueError:
        raise RuntimeError("استجابة API ليست JSON.")

def pct(v):
    try:
        if pd.isna(v): return None
        v = float(v)
        return v * 100 if 0 <= v <= 1 else v
    except (ValueError, TypeError):
        return None

def money(v):
    try: return f"{float(v):,.0f}"
    except (ValueError, TypeError): return "—"

def chart_style(fig, height=370):
    fig.update_layout(
        height=height, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Cairo", color="#334E68"),
        margin=dict(l=15,r=15,t=55,b=15)
    )
    fig.update_yaxes(gridcolor="#E8EEF4", zeroline=False)
    fig.update_xaxes(showgrid=False)
    return fig

def recommendation(row):
    orders = float(row.get("orders", 0) or 0)
    delivered = float(row.get("delivered", 0) or 0)
    conf, delivery = row.get("confirmation_rate"), row.get("delivery_rate")
    if pd.notna(conf) and orders >= 20 and conf < 45:
        return "عالية", "التأكيد منخفض", "راجع الجمهور ونص الإعلان ووضوح العرض."
    if pd.notna(delivery) and delivered >= 10 and delivery < 80:
        return "عالية", "التسليم منخفض", "راجع المرتجعات وتوقعات العميل وجودة المنتج والشحن."
    if pd.notna(conf) and conf >= 70 and pd.notna(delivery) and delivery >= 90 and delivered >= 10:
        return "متوسطة", "نتائج جيدة", "راقب استمرار الأداء وراجع تكلفة الإعلان قبل التوسع."
    if orders < 20 or delivered < 10:
        return "منخفضة", "بيانات محدودة", "اجمع بيانات أكثر قبل اتخاذ قرار نهائي."
    return "متوسطة", "تحتاج متابعة", "قارن الحملة بفترة أطول وبحملات مشابهة."

st.markdown("""
<div style="text-align:right">
<div style="color:#167D9A;font-weight:800;font-size:13px">WESELL • MARKETING ANALYTICS</div>
<h1 style="margin:0;font-weight:800">لوحة تحليل الحملات الإعلانية</h1>
<p style="color:#627D98">تحليل مباشر للحملات والمنتجات وتوصيات التحسين.</p>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("## ⚙️ إعدادات التحليل")
    today = date.today()
    start = st.date_input("من تاريخ", today - timedelta(days=10))
    end = st.date_input("إلى تاريخ", today)
    group_by = st.selectbox("تجميع البيانات", ["source_campaign", "campaign", "source"])
    limit = st.slider("حد المجموعات", 10, 100, 100, 10)
    hide_unknown = st.checkbox("إخفاء الحملات غير المعروفة", True)
    refresh = st.button("🔄 تحديث البيانات", use_container_width=True)

if not TOKEN:
    st.error("لم يتم العثور على WESELL_API_TOKEN. أضفه في Streamlit Cloud → Settings → Secrets، أو في ملف .env بجانب app.py عند التشغيل المحلي.")
    st.stop()
if start > end:
    st.error("تاريخ البداية يجب ألا يتجاوز تاريخ النهاية.")
    st.stop()

@st.cache_data(ttl=300, show_spinner=False)
def get_traffic(d1, d2, grouping, row_limit):
    return api_get("/api/v1/reports/traffic-sources", {
        "from": str(d1), "to": str(d2),
        "group_by": grouping, "limit": int(row_limit)
    })

@st.cache_data(ttl=300, show_spinner=False)
def get_campaign_products(d1, d2, campaign_id):
    return api_get("/api/v1/reports/orders-analytics", {
        "from": str(d1), "to": str(d2),
        "utm_campaign": str(campaign_id), "product_limit": 100
    })

if refresh:
    st.cache_data.clear()

try:
    with st.spinner("جاري تحميل الحملات من WeSell..."):
        payload = get_traffic(start, end, group_by, limit)
except Exception as e:
    st.error(str(e))
    st.stop()

raw = payload.get("data", [])
if isinstance(raw, dict):
    raw = raw.get("sources", raw.get("campaigns", []))
df = pd.DataFrame(raw or [])
meta = payload.get("meta", {}) or {}
totals = meta.get("totals", {}) or {}

if df.empty:
    st.warning("لا توجد بيانات حملات في الفترة المحددة.")
    st.stop()

for col in ["orders","revenue","confirmed","delivered","returned","canceled","pending","actioned"]:
    if col not in df: df[col] = 0
    df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
for col in ["confirmation_rate","actioned_confirmation_rate","delivery_rate","delivery_rate_of_total","actioned_delivery_rate"]:
    if col in df: df[col] = df[col].apply(pct)
if "source" not in df: df["source"] = "unknown"
if "campaign" not in df: df["campaign"] = "unknown"
df["source"] = df["source"].fillna("unknown").astype(str)
df["campaign"] = df["campaign"].fillna("unknown").astype(str)
df["campaign_label"] = df["source"] + " / " + df["campaign"]

if hide_unknown:
    df = df[(df.source.str.lower() != "unknown") & (df.campaign.str.lower() != "unknown")].copy()
if df.empty:
    st.warning("لا توجد حملات بعد تطبيق الفلاتر.")
    st.stop()

tracked, total_orders = meta.get("tracked_orders"), meta.get("total_orders")
if tracked is not None and total_orders:
    coverage = int(tracked) / int(total_orders) * 100
    st.info(f"تغطية الإسناد: {coverage:.1f}% ({int(tracked):,} من {int(total_orders):,} طلب).")
if meta.get("truncated"):
    st.warning("قائمة الحملات مختصرة من API (truncated). قد توجد حملات أخرى غير ظاهرة.")

st.markdown("### 📌 مؤشرات الأداء")
k = totals if totals else {
    "orders":df.orders.sum(),"revenue":df.revenue.sum(),"confirmed":df.confirmed.sum(),
    "delivered":df.delivered.sum(),"returned":df.returned.sum()
}
cols = st.columns(6)
labels = [
    ("الطلبات المسندة", f"{float(k.get('orders',0) or 0):,.0f}"),
    ("الإيرادات", money(k.get("revenue"))),
    ("تم التأكيد", f"{float(k.get('confirmed',0) or 0):,.0f}"),
    ("تم التسليم", f"{float(k.get('delivered',0) or 0):,.0f}"),
    ("المرتجعات", f"{float(k.get('returned',0) or 0):,.0f}"),
    ("معدل التأكيد", (f"{pct(k.get('confirmation_rate')):.1f}%" if pct(k.get('confirmation_rate')) is not None else "—"))
]
for col, (label, value) in zip(cols, labels):
    col.metric(label, value)
st.caption("البطاقات تستخدم meta.totals عند توفره؛ الرسوم تعرض الحملات المعادة ضمن حد النتائج.")
st.divider()

st.markdown("### 🔎 تصفية الحملات")
f1, f2 = st.columns(2)
with f1:
    sources = sorted(df.source.unique().tolist())
    selected_sources = st.multiselect("المصدر", sources, default=sources)
with f2:
    search = st.text_input("بحث برقم الحملة")
view = df[df.source.isin(selected_sources)].copy()
if search.strip():
    view = view[view.campaign.str.contains(search.strip(), case=False, na=False)]
if view.empty:
    st.warning("لا توجد نتائج مطابقة.")
    st.stop()

st.markdown("### 📊 الرسوم البيانية")
a, b = st.columns(2)
with a:
    top = view.nlargest(10, "delivered").sort_values("delivered")
    fig = px.bar(top, x="delivered", y="campaign_label", orientation="h",
                 color="delivered", color_continuous_scale=["#B9DCE5","#167D9A"],
                 title="أفضل الحملات حسب الطلبات المسلّمة",
                 labels={"delivered":"الطلبات المسلّمة","campaign_label":"الحملة"})
    fig.update_layout(coloraxis_showscale=False)
    st.plotly_chart(chart_style(fig, 420), use_container_width=True)
with b:
    top = view.nlargest(10, "revenue").sort_values("revenue")
    fig = px.bar(top, x="revenue", y="campaign_label", orientation="h",
                 color="revenue", color_continuous_scale=["#C9D9EF","#476A9B"],
                 title="أعلى الحملات حسب الإيرادات",
                 labels={"revenue":"الإيرادات","campaign_label":"الحملة"})
    fig.update_layout(coloraxis_showscale=False)
    st.plotly_chart(chart_style(fig, 420), use_container_width=True)

c, d = st.columns(2)
with c:
    fig = px.scatter(view, x="orders", y="delivery_rate", size="revenue",
                     color="source", hover_name="campaign",
                     title="حجم الطلبات مقابل معدل التسليم",
                     labels={"orders":"الطلبات","delivery_rate":"معدل التسليم %","source":"المصدر"})
    st.plotly_chart(chart_style(fig, 380), use_container_width=True)
with d:
    src = view.groupby("source", as_index=False).orders.sum()
    fig = px.pie(src, names="source", values="orders", hole=.58,
                 title="توزيع الطلبات حسب المصدر",
                 color_discrete_sequence=["#167D9A","#5B8E7D","#E0A458","#7B83B5","#B8A1C9"])
    fig.update_traces(textposition="inside", textinfo="percent+label")
    st.plotly_chart(chart_style(fig, 380), use_container_width=True)

st.divider()
st.markdown("### 🧾 مقارنة الحملات")
show_cols = [c for c in ["campaign","source","orders","revenue","confirmed","delivered","returned",
                         "confirmation_rate","delivery_rate","delivery_rate_of_total"] if c in view]
table = view[show_cols].sort_values("delivered", ascending=False).rename(columns={
    "campaign":"الحملة","source":"المصدر","orders":"الطلبات","revenue":"الإيرادات",
    "confirmed":"المؤكد","delivered":"المسلّم","returned":"المرتجع",
    "confirmation_rate":"معدل التأكيد %","delivery_rate":"معدل التسليم %",
    "delivery_rate_of_total":"التسليم من إجمالي الطلبات %"
})
st.dataframe(table, use_container_width=True, hide_index=True)

st.markdown("### 🎯 المنتجات داخل الحملة")
view["choice"] = view.source + " | " + view.campaign
choice = st.selectbox("اختر الحملة", view.choice.tolist())
selected = view[view.choice == choice].iloc[0]
campaign_id = str(selected.campaign)
m = st.columns(4)
m[0].metric("الطلبات", f"{selected.orders:,.0f}")
m[1].metric("الإيرادات", money(selected.revenue))
m[2].metric("معدل التأكيد", f"{selected.confirmation_rate:.1f}%" if pd.notna(selected.confirmation_rate) else "—")
m[3].metric("معدل التسليم", f"{selected.delivery_rate:.1f}%" if pd.notna(selected.delivery_rate) else "—")

try:
    with st.spinner("جاري جلب منتجات الحملة..."):
        p = get_campaign_products(start, end, campaign_id)
    applied = (p.get("meta", {}) or {}).get("filters", {}) or {}
    if str(applied.get("utm_campaign")) != campaign_id:
        st.error("لم يؤكد API تطبيق فلتر الحملة؛ لم نعرض المنتجات لتجنب نسب بيانات بشكل خاطئ.")
    else:
        products = (p.get("data", {}) or {}).get("products", []) or []
        pdf = pd.DataFrame(products)
        if pdf.empty:
            st.info("لا توجد منتجات راجعة لهذه الحملة في الفترة.")
        elif "name" in pdf and "quantity" in pdf:
            pdf["quantity"] = pd.to_numeric(pdf.quantity, errors="coerce").fillna(0)
            pdf = pdf.sort_values("quantity", ascending=False)
            x, y = st.columns([1.1,1])
            with x:
                fig = px.bar(pdf.head(10).sort_values("quantity"), x="quantity", y="name",
                             orientation="h", color="quantity",
                             color_continuous_scale=["#C8E5DF","#398A78"],
                             title="أكثر المنتجات كمية داخل الحملة",
                             labels={"quantity":"الكمية","name":"المنتج"})
                fig.update_layout(coloraxis_showscale=False)
                st.plotly_chart(chart_style(fig, 390), use_container_width=True)
            with y:
                pc = [c for c in ["name","quantity","uuid"] if c in pdf]
                st.dataframe(pdf[pc].rename(columns={"name":"المنتج","quantity":"الكمية","uuid":"معرّف المنتج"}),
                             use_container_width=True, hide_index=True)
        else:
            st.dataframe(pdf, use_container_width=True, hide_index=True)
except Exception as e:
    st.warning(f"تعذر تحميل منتجات الحملة: {e}")

st.divider()
st.markdown("### 💡 توصيات تحسين الحملات")
recs = []
for _, row in view.iterrows():
    priority, issue, action = recommendation(row)
    recs.append({"الحملة":row.campaign,"المصدر":row.source,"الأولوية":priority,
                 "الملاحظة":issue,"الاقتراح":action})
rec_df = pd.DataFrame(recs)
rank = {"عالية":0,"متوسطة":1,"منخفضة":2}
rec_df["_rank"] = rec_df["الأولوية"].map(rank)
st.dataframe(rec_df.sort_values(["_rank","الحملة"]).drop(columns="_rank"),
             use_container_width=True, hide_index=True)

st.caption("التوصيات قواعد أولية وليست حكمًا على الربحية. لا يمكن حساب ROAS دون تكلفة الإعلان.")
st.caption(f"آخر تحميل: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')} | التخزين المؤقت 5 دقائق.")

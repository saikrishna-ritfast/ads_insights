import streamlit as st
import pandas as pd
import numpy as np
import os
from modules.monthly_insights import compute_monthly_insights
from modules.weekly_insights import compute_weekly_insights
from modules.festival_insights import compute_festival_insights
from modules.position_insights import compute_position_efficiency
from modules.campaign_insights import compute_campaign_lead_performance
from modules.feature_prediction import compute_future_predictions


uploaded_files = st.file_uploader(
    "Upload files", accept_multiple_files=True , type=["xlsx", "xls"],
)

saved_paths = []

if uploaded_files:
    for uploaded_file in uploaded_files:

        save_path = f"files/{uploaded_file.name}"

        # Write file to disk
        with open(save_path, "wb") as f:
            f.write(uploaded_file.getbuffer())

        saved_paths.append(save_path)
        st.success(f"Saved: {save_path}")

if saved_paths:
    file_path = st.selectbox(
        "Select which uploaded file to load:",
        options=saved_paths,
        index=0 
    )
    st.info(f"Using file: {file_path}")
else:
    st.warning("Please upload at least one Excel file.")
    st.stop()

@st.cache_data
def load_data(path):
    try:
        df = pd.read_excel(path, engine="openpyxl")
    except Exception:
        df = pd.read_excel(path)
    return df

try:
    df = load_data(file_path)
except Exception as e:
    st.error(f"Error loading file: {e}")
    st.stop()

st.subheader("Raw Data Sample")
st.dataframe(df.head(200))



# -----------------------------
# Data Cleaning & Validation
# -----------------------------
def clean_validate(df):
    df = df.copy()

    expected_cols = [
        "id", "fb_ad_id", "fb_ad_set_id", "fb_campaign_id", "project_id",
        "publisher_platform", "platform_position", "cpc", "cpm", "ctr",
        "spend", "cost_per_inline_link_click", "frequency",
        "inline_link_click_ctr", "clicks", "impressions", "reach",
        "leads", "onsite_web_lead", "onsite_lead_grouped",
        "inline_link_clicks", "start_date", "end_date", "metadata",
        "updated_at", "created_at", "is_active"
    ]

    # Ensure all expected columns exist
    for c in expected_cols:
        if c not in df.columns:
            df[c] = pd.NA

    # Convert dates
    if "start_date" in df.columns:
        df["start_date"] = pd.to_datetime(df["start_date"], errors="coerce")

    if "updated_at" in df.columns:
        df["updated_at"] = pd.to_datetime(df["updated_at"], errors="coerce")

    # Convert spend
    if "spend" in df.columns:
        df["spend"] = pd.to_numeric(df["spend"], errors="coerce").fillna(0.0)
    else:
        df["spend"] = 0.0

    # Create parsed_date if missing
    if "parsed_date" not in df.columns:
        if df["start_date"].notna().any():
            df["parsed_date"] = df["start_date"]
        elif df["updated_at"].notna().any():
            df["parsed_date"] = df["updated_at"]
        else:
            df["parsed_date"] = pd.NaT

    return df


df_clean = clean_validate(df)


# -----------------------------
# Weekly Summary (Continue your logic below)
# -----------------------------

st.markdown("---")
st.header("Monthly Spend")

monthly_result = None
try:
    monthly_result = compute_monthly_insights(df_clean)
except Exception as e:
    st.error(f"Monthly module raised exception: {e}")

def plot_monthly_fallback(df):
    df2 = df.copy()
    if "parsed_date" not in df2.columns:
        st.warning("No parsed_date column available for fallback monthly chart.")
        return
    df2 = df2[df2["parsed_date"].notna()].copy()
    if df2.empty:
        st.warning("No parsed dates to plot monthly fallback.")
        return
    df2["month"] = df2["parsed_date"].dt.to_period("M").dt.to_timestamp()
    monthly_fb = df2.groupby("month", as_index=False)["spend"].sum().sort_values("month")
    st.subheader("Monthly Spend (fallback computed)")
    st.write(monthly_fb)
    import plotly.express as px
    if not monthly_fb.empty:
        bar_fig = px.bar(monthly_fb, x="month", y="spend", title="Monthly Spend (fallback)", labels={"month":"Month","spend":"Spend"})
        line_fig = px.line(monthly_fb, x="month", y="spend", title="Monthly Spend Trend (fallback)", markers=True, labels={"month":"Month","spend":"Spend"})
        st.plotly_chart(bar_fig, use_container_width=True)
        st.plotly_chart(line_fig, use_container_width=True)

if monthly_result is None or "error" in monthly_result:
    st.warning("Monthly module did not return valid results. Showing diagnostics and fallback charts where possible.")
    # show diagnostics
    st.write("Monthly module output:", monthly_result)
    st.write("Data snapshot for monthly computation:")
    st.dataframe(df_clean.loc[:, [c for c in ["parsed_date","start_date","updated_at","spend"] if c in df_clean.columns]].head(50))
    plot_monthly_fallback(df_clean)
else:
    # Display module outputs normally
    st.plotly_chart(monthly_result["monthly_bar_chart"], use_container_width=True)
    st.plotly_chart(monthly_result["monthly_line_chart"], use_container_width=True)
    st.subheader("Monthly Summary")
    st.write(monthly_result["monthly_table"])
    st.markdown("**Summary:**")
    st.write(monthly_result["summary_text"])



st.markdown("---")
st.header("Weekly & Week-of-Month Spend Analysis (Diagnostics + Visuals)")

weekly_result = None
try:
    weekly_result = compute_weekly_insights(df_clean)
except Exception as e:
    st.error(f"Weekly module raised exception: {e}")

def plot_weekly_fallback(df):
    df2 = df.copy()
    if "parsed_date" not in df2.columns:
        st.warning("No parsed_date column available for fallback weekly chart.")
        return
    df2 = df2[df2["parsed_date"].notna()].copy()
    if df2.empty:
        st.warning("No parsed dates to plot weekly fallback.")
        return
    df2["iso_week"] = df2["parsed_date"].dt.isocalendar().week
    df2["year"] = df2["parsed_date"].dt.isocalendar().year
    weekly_fb = df2.groupby(["year","iso_week"], as_index=False)["spend"].sum().sort_values(["year","iso_week"])
    weekly_fb["week_label"] = weekly_fb.apply(lambda r: f"{int(r['year'])}-W{int(r['iso_week']):02d}", axis=1)
    st.subheader("Weekly Spend (fallback computed)")
    st.write(weekly_fb.head(50))
    import plotly.express as px
    if not weekly_fb.empty:
        weekly_fig = px.line(weekly_fb, x="week_label", y="spend", title="Weekly Spend Trend (fallback)", markers=True, labels={"week_label":"Week","spend":"Spend"})
        st.plotly_chart(weekly_fig, use_container_width=True)

if weekly_result is None or "error" in weekly_result:
    st.warning("Weekly module did not return valid results. Showing diagnostics and fallback charts where possible.")
    st.write("Weekly module output:", weekly_result)
    st.write("Data snapshot for weekly computation:")
    st.dataframe(df_clean.loc[:, [c for c in ["parsed_date","start_date","updated_at","spend"] if c in df_clean.columns]].head(200))
    plot_weekly_fallback(df_clean)
else:
    st.plotly_chart(weekly_result["weekly_line_chart"], use_container_width=True)
    st.plotly_chart(weekly_result["week_of_month_bar_chart"], use_container_width=True)
    st.subheader("Weekly Summary")
    st.write(weekly_result["summary_text"])
    st.write("Weekly table (year, iso_week, spend):")
    st.dataframe(weekly_result["weekly_table"])
    st.write("Week-of-month table (week_of_month, spend):")
    st.dataframe(weekly_result["week_of_month_table"])

# st.markdown("---")
# st.header("Festival / Holiday Detection (Diagnostics)")

# fest_result = None
# try:
#     # determine highest month timestamp from monthly_result if available, else compute fallback
#     highest_month_timestamp = None
#     if monthly_result and "monthly_table" in monthly_result and not monthly_result["monthly_table"].empty:
#         highest_row = monthly_result["monthly_table"].loc[monthly_result["monthly_table"]["spend"].idxmax()]
#         highest_month_timestamp = highest_row["month"]
#     else:
#         # fallback: compute month from parsed_date if possible
#         if "parsed_date" in df_clean.columns and df_clean["parsed_date"].notna().any():
#             tmp = df_clean.copy()
#             tmp["month"] = tmp["parsed_date"].dt.to_period("M").dt.to_timestamp()
#             if not tmp["month"].isna().all():
#                 highest_row = tmp.groupby("month", as_index=False)["spend"].sum().sort_values("spend", ascending=False).head(1)
#                 if not highest_row.empty:
#                     highest_month_timestamp = highest_row.iloc[0]["month"]
#     fest_result = compute_festival_insights(df_clean, highest_month_timestamp)
# except Exception as e:
#     st.error(f"Festival module raised exception: {e}")

# if fest_result is None or ("festival_related" in fest_result and not isinstance(fest_result["festival_related"], bool) and "error" in fest_result):
#     st.warning("Festival module did not return valid results.")
#     st.write("Festival module output:", fest_result)
# else:
#     st.write(fest_result)
#     st.markdown("**Festival Detection Explanation:**")
#     st.write(fest_result.get("explanation_text", ""))


st.markdown("---")
st.header("Festival / Holiday Detection (Diagnostics)")

fest_result = None
try:
    # determine highest month timestamp
    highest_month_timestamp = None
    if monthly_result and "monthly_table" in monthly_result and not monthly_result["monthly_table"].empty:
        highest_row = monthly_result["monthly_table"].loc[monthly_result["monthly_table"]["spend"].idxmax()]
        highest_month_timestamp = highest_row["month"]
    else:
        # fallback: compute month from parsed_date if possible
        if "parsed_date" in df_clean.columns and df_clean["parsed_date"].notna().any():
            tmp = df_clean.copy()
            tmp["month"] = tmp["parsed_date"].dt.to_period("M").dt.to_timestamp()
            if not tmp["month"].isna().all():
                highest_row = (
                    tmp.groupby("month", as_index=False)["spend"]
                    .sum()
                    .sort_values("spend", ascending=False)
                    .head(1)
                )
                if not highest_row.empty:
                    highest_month_timestamp = highest_row.iloc[0]["month"]

    fest_result = compute_festival_insights(df_clean, highest_month_timestamp)

except Exception as e:
    st.error(f"Festival module raised exception: {e}")

# INVALID result check
if (
    fest_result is None
    or ("festival_related" in fest_result
        and not isinstance(fest_result["festival_related"], bool)
        and "error" in fest_result)
):
    st.warning("Festival module did not return valid results.")
    st.write("Festival module output:", fest_result)

else:
    st.markdown("### Festival Detection Explanation")
    st.write(fest_result.get("explanation_text", ""))

    # Festival chart
    if fest_result.get("chart"):
        st.plotly_chart(fest_result["chart"], use_container_width=True)

    # Impact summary
    if fest_result.get("impact_summary"):
        st.markdown("### Festival Impact Summary")
        st.write(fest_result["impact_summary"])

    # Impact chart
    if fest_result.get("impact_chart"):
        st.plotly_chart(fest_result["impact_chart"], use_container_width=True)


st.markdown("---")
st.header("Performance Efficiency by Position")

position_result = compute_position_efficiency(df_clean)

st.subheader("Performance by Position Table")
st.dataframe(position_result["table"])

st.plotly_chart(position_result["impressions_chart"], use_container_width=True)
st.plotly_chart(position_result["ctr_chart"], use_container_width=True)
st.plotly_chart(position_result["conversion_chart"], use_container_width=True)
st.plotly_chart(position_result["cpl_chart"], use_container_width=True)

st.subheader("Insights Summary")
st.write(position_result["summary_text"])

st.markdown("---")
st.header("Module 5 — Campaign Lead Performance Analysis")

campaign_result = compute_campaign_lead_performance(df_clean)

st.subheader("Campaign Performance Table")
st.dataframe(campaign_result["table"])

st.plotly_chart(campaign_result["leads_chart"], use_container_width=True)
st.plotly_chart(campaign_result["cpl_chart"], use_container_width=True)
st.plotly_chart(campaign_result["conversion_chart"], use_container_width=True)

st.subheader("Insights Summary")
st.write(campaign_result["summary_text"])

st.markdown("---")
st.header("Feature Prediction — Next Month Forecast")

pred_result = None
try:
    # Prefer module-provided monthly table
    monthly_df_for_pred = None
    if monthly_result and "monthly_table" in monthly_result and not monthly_result["monthly_table"].empty:
        monthly_df_for_pred = monthly_result["monthly_table"][ ["month", "spend"] ].copy()
    else:
        # fallback: compute monthly sums from parsed_date
        tmp = df_clean.copy()
        if "parsed_date" in tmp.columns and tmp["parsed_date"].notna().any():
            tmp["month"] = tmp["parsed_date"].dt.to_period("M").dt.to_timestamp()
            monthly_df_for_pred = tmp.groupby("month", as_index=False)["spend"].sum().sort_values("month")

    if monthly_df_for_pred is None or monthly_df_for_pred.empty:
        st.warning("Not enough monthly data available to produce a forecast.")
    else:
        pred_result = compute_future_predictions(monthly_df_for_pred, periods=1)
except Exception as e:
    st.error(f"Feature prediction module raised exception: {e}")

if pred_result:
    st.plotly_chart(pred_result["forecast_chart"], use_container_width=True)
    st.subheader("Forecast Table")
    st.dataframe(pred_result["forecast_table"])
    st.markdown("**Forecast Summary**")
    st.write(pred_result["summary_text"])

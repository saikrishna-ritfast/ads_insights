import pandas as pd
import numpy as np
import plotly.express as px
import streamlit as st


def safe_parse_dates(df):
    if "start_date" in df.columns and df["start_date"].notna().any():
        df["parsed_date"] = pd.to_datetime(df["start_date"], errors="coerce")
    elif "updated_at" in df.columns and df["updated_at"].notna().any():
        df["parsed_date"] = pd.to_datetime(df["updated_at"], errors="coerce")
    else:
        df["parsed_date"] = pd.NaT
    return df


def compute_monthly_insights(df):
    df = df.copy()
    df = safe_parse_dates(df)

    df = df[df["parsed_date"].notna()].reset_index(drop=True)

    if df.empty or "spend" not in df.columns or df["spend"].astype(float).sum() == 0:
        return {"error": "Insufficient data for analysis"}

    df["month"] = df["parsed_date"].dt.to_period("M").dt.to_timestamp()

    monthly = (
        df.groupby("month", as_index=False)["spend"]
        .sum()
        .sort_values("month")
    )
    monthly["spend"] = monthly["spend"].astype(float)

    avg_spend = monthly["spend"].mean()
    top_row = monthly.loc[monthly["spend"].idxmax()]

    highest_month = pd.to_datetime(top_row["month"]).strftime("%B %Y")
    highest_value = float(top_row["spend"])

    diff_str = (
        f"{((highest_value - avg_spend) / avg_spend * 100):.1f}% higher"
        if avg_spend != 0
        else "N/A"
    )

 
    bar_fig = px.bar(
        monthly,
        x="month",
        y="spend",
        color="spend",
        color_continuous_scale="Plasma",   # Attractive gradient
        title="Monthly Spend (Attractive Bar Chart)",
        labels={"month": "Month", "spend": "Spend"},
    )
    bar_fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="white",
        plot_bgcolor="white",
        title_font_size=24,
        xaxis_title_font_size=16,
        yaxis_title_font_size=16,
    )


    line_fig = px.line(
        monthly,
        x="month",
        y="spend",
        title="Monthly Spend Trend",

        markers=True,
    )
    line_fig.update_traces(line=dict(width=3))
    line_fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="white",
        plot_bgcolor="white",
        title_font_size=24,
        xaxis_title_font_size=16,
        yaxis_title_font_size=16,
    )

    summary_text = (
        f"Highest spend month: **{highest_month}** with **{highest_value:.2f}**. "
        f"Average monthly spend: **{avg_spend:.2f}**. Difference vs avg: **{diff_str}**."
    )

    return {
        "monthly_table": monthly,
        "highest_month": highest_month,
        "highest_value": highest_value,
        "average_spend": float(avg_spend),
        "difference_vs_avg": diff_str,
        "monthly_bar_chart": bar_fig,
        "monthly_line_chart": line_fig,
        "summary_text": summary_text
    }

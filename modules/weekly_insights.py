import pandas as pd
import numpy as np
import plotly.express as px


def compute_weekly_insights(df):
    df = df.copy()

    if "parsed_date" not in df.columns:
        if "start_date" in df.columns and df["start_date"].notna().any():
            df["parsed_date"] = pd.to_datetime(df["start_date"], errors="coerce")
        elif "updated_at" in df.columns and df["updated_at"].notna().any():
            df["parsed_date"] = pd.to_datetime(df["updated_at"], errors="coerce")
        else:
            df["parsed_date"] = pd.NaT

    df = df[df["parsed_date"].notna()].reset_index(drop=True)

    if df.empty or "spend" not in df.columns or df["spend"].astype(float).sum() == 0:
        return {"error": "Insufficient data for analysis"}

    df["iso_week"] = df["parsed_date"].dt.isocalendar().week
    df["year"] = df["parsed_date"].dt.isocalendar().year

    df["day"] = df["parsed_date"].dt.day
    df["week_of_month"] = ((df["day"] - 1) // 7 + 1).astype(int)

    # Weekly Spend (ISO Week)
    weekly = (
        df.groupby(["year", "iso_week"], as_index=False)["spend"]
        .sum()
        .sort_values(["year", "iso_week"])
    )

    # Week-of-month spend
    wom = (
        df.groupby("week_of_month", as_index=False)["spend"]
        .sum()
        .sort_values("week_of_month")
    )

    top_week = top_week_year = None
    if not weekly.empty:
        top_week_row = weekly.loc[weekly["spend"].idxmax()]
        top_week = int(top_week_row["iso_week"])
        top_week_year = int(top_week_row["year"])

    top_week_of_month = None
    if not wom.empty:
        top_wom_row = wom.loc[wom["spend"].idxmax()]
        top_week_of_month = int(top_wom_row["week_of_month"])

    weekly["week_label"] = weekly.apply(
        lambda r: f"{int(r['year'])}-W{int(r['iso_week']):02d}",
        axis=1
    )


    # Weekly Trend Chart
    weekly_fig = px.line(
        weekly,
        x="week_label",
        y="spend",
        markers=True,
        title="Weekly Spend Trend (ISO Week)",
        color="spend",
    )
    weekly_fig.update_layout(
        template="plotly_dark",
        title_font_size=24,
        xaxis_title="ISO Week",
        yaxis_title="Spend"
    )

    # Week-of-month Chart
    wom_fig = px.bar(
        wom,
        x="week_of_month",
        y="spend",
        color="spend",
        color_continuous_scale="Plasma",
        title="Spend by Week-of-Month",
        labels={"week_of_month": "Week of Month", "spend": "Spend"}
    )
    wom_fig.update_layout(
        template="plotly_dark",
        title_font_size=24,
        xaxis_title="Week of Month",
        yaxis_title="Spend"
    )

    summary_text = "### Weekly Insights Summary\n"

    if top_week is not None:
        summary_text += (
            f"- **Top ISO Week:** `{top_week}` in **{top_week_year}** "
            f"with spend **{float(top_week_row['spend']):.2f}**\n"
        )

    if top_week_of_month is not None:
        summary_text += (
            f"- **Top Week-of-Month:** `{top_week_of_month}` "
            f"with spend **{float(top_wom_row['spend']):.2f}**\n"
        )

    return {
        "weekly_table": weekly,
        "week_of_month_table": wom,
        "top_week": top_week,
        "top_week_year": top_week_year,
        "top_week_of_month": top_week_of_month,
        "weekly_line_chart": weekly_fig,
        "week_of_month_bar_chart": wom_fig,
        "summary_text": summary_text
    }

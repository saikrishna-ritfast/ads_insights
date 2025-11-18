import pandas as pd
import numpy as np
import holidays
import plotly.express as px


def compute_festival_insights(df, highest_month_timestamp):
    df = df.copy()

    if pd.isna(highest_month_timestamp):
        return {
            "festival_related": False,
            "festivals_detected": [],
            "festival_dates": [],
            "explanation_text": "⚠ No highest month available for festival detection.",
            "chart": None,
            "impact_chart": None,
            "impact_summary": ""
        }

    if "parsed_date" in df.columns:
        date_col = df["parsed_date"]
    elif "start_date" in df.columns:
        date_col = df["start_date"]
    elif "updated_at" in df.columns:
        date_col = df["updated_at"]
    else:
        date_col = pd.Series([pd.NaT] * len(df))

    df["parsed_date"] = pd.to_datetime(date_col, errors="coerce")
    df = df[df["parsed_date"].notna()].reset_index(drop=True)

    if df.empty:
        return {
            "festival_related": False,
            "festivals_detected": [],
            "festival_dates": [],
            "explanation_text": "⚠ No valid dates available for festival analysis.",
            "chart": None,
            "impact_chart": None,
            "impact_summary": ""
        }

    target_dt = pd.to_datetime(highest_month_timestamp)
    target_year = target_dt.year
    target_month = target_dt.month

    month_df = df[df["parsed_date"].dt.month == target_month].copy()

    if month_df.empty:
        return {
            "festival_related": False,
            "festivals_detected": [],
            "festival_dates": [],
            "explanation_text": f"⚠ No data found in {target_dt.strftime('%B %Y')}.",
            "chart": None,
            "impact_chart": None,
            "impact_summary": ""
        }

    india_holidays = holidays.IN(years=target_year)

    detected_festivals = {}
    unique_dates = pd.to_datetime(month_df["parsed_date"].dt.date.unique())

    for date_val in unique_dates:
        if date_val in india_holidays:
            festival_name = india_holidays.get(date_val)
            formatted_date = date_val.strftime("%Y-%m-%d")
            detected_festivals.setdefault(festival_name, []).append(formatted_date)

    festivals = list(detected_festivals.keys())
    festival_dates = sorted([d for dates in detected_festivals.values() for d in dates])
    is_related = len(festivals) > 0

    chart_fig = None
    if is_related:
        chart_data = pd.DataFrame({
            "festival_date": pd.to_datetime(festival_dates),
            "festival_name": [
                fest for fest, dates in detected_festivals.items() for _ in dates
            ],
            "count": 1
        })

        chart_fig = px.bar(
            chart_data,
            x=chart_data["festival_date"].dt.strftime("%Y-%m-%d"),
            y="count",
            color="festival_name",
            title=f"Festival Dates in {target_dt.strftime('%B %Y')}",
            labels={"festival_date": "Festival Date", "count": "", "festival_name": "Festival"}
        )

        chart_fig.update_layout(xaxis_tickangle=45, height=350)

    impact_chart = None
    impact_summary = ""

    if is_related and "spend" in df.columns:

        month_df["date_str"] = month_df["parsed_date"].dt.strftime("%Y-%m-%d")

        month_df["is_festival"] = month_df["date_str"].isin(festival_dates)

        # Total spend
        festival_spend = month_df[month_df["is_festival"]]["spend"].sum()
        non_festival_spend = month_df[~month_df["is_festival"]]["spend"].sum()

        # Spend per day
        f_days = month_df[month_df["is_festival"]]["date_str"].nunique()
        nf_days = month_df[~month_df["is_festival"]]["date_str"].nunique()

        spend_per_festival_day = festival_spend / f_days if f_days else 0
        spend_per_non_festival_day = non_festival_spend / nf_days if nf_days else 0

        # Impact score
        if spend_per_non_festival_day == 0:
            impact_percent = 0
        else:
            impact_percent = (
                (spend_per_festival_day - spend_per_non_festival_day) /
                spend_per_non_festival_day
            ) * 100

        # Create impact chart
        impact_df = pd.DataFrame({
            "type": ["Festival Days", "Non-Festival Days"],
            "spend_per_day": [spend_per_festival_day, spend_per_non_festival_day]
        })

        impact_chart = px.bar(
            impact_df,
            x="type",
            y="spend_per_day",
            title="Festival vs Non-Festival Spend Per Day",
            labels={"type": "", "spend_per_day": "Spend per Day"},
            color="type"
        )

        impact_chart.update_layout(height=350)

        # Summary text
        if impact_percent > 0:
            impact_summary = (
                f"📈 **Festival Impact:** Spend increased by **{impact_percent:.2f}%** "
                f"on festival days compared to non-festival days."
            )
        else:
            impact_summary = (
                f"📉 **Festival Impact:** Spend decreased by **{abs(impact_percent):.2f}%** "
                f"on festival days compared to non-festival days."
            )

    if is_related:
        explanation = (
            f"🎉 **Festivals detected in {target_dt.strftime('%B %Y')}:**\n\n" +
            "\n".join([
                f"- **{fest}** on {', '.join(dates)}"
                for fest, dates in detected_festivals.items()
            ])
        )
    else:
        explanation = f"ℹ No major Indian holidays detected in {target_dt.strftime('%B %Y')}."

    return {
        "festival_related": is_related,
        "festivals_detected": festivals,
        "festival_dates": festival_dates,
        "explanation_text": explanation,
        "chart": chart_fig,
        "impact_chart": impact_chart,
        "impact_summary": impact_summary
    }

import pandas as pd
import numpy as np
import plotly.express as px


def compute_position_efficiency(df):
    df = df.copy()

    # Required columns
    required_cols = ["platform_position", "impressions", "clicks", "ctr", "leads", "spend"]
    for col in required_cols:
        if col not in df.columns:
            df[col] = 0

    # Clean numeric fields
    for col in ["impressions", "clicks", "ctr", "leads", "spend"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    df["platform_position"] = df["platform_position"].astype(str)

    
    invalid_positions = ["unknown", "nan", "none", "", " ", "null"]
    
    # Normalize
    df["platform_position"] = df["platform_position"].str.strip().str.lower()

    # Remove invalids
    df = df[~df["platform_position"].isin(invalid_positions)]

    if df.empty:
        return {
            "table": pd.DataFrame(),
            "impressions_chart": None,
            "ctr_chart": None,
            "conversion_chart": None,
            "cpl_chart": None,
            "summary_text": "No valid platform positions found."
        }

    # Aggregate metrics
    position = df.groupby("platform_position", as_index=False).agg({
        "impressions": "sum",
        "clicks": "sum",
        "ctr": "mean",
        "leads": "sum",
        "spend": "sum"
    })

    # Derived KPIs
    position["conversion_rate"] = np.where(
        position["impressions"] > 0,
        (position["leads"] / position["impressions"]) * 100,
        0
    )

    position["cost_per_lead"] = np.where(
        position["leads"] > 0,
        position["spend"] / position["leads"],
        np.nan
    )


    impressions_fig = px.bar(
        position, x="platform_position", y="impressions",
        color="impressions", color_continuous_scale="Viridis",
        title=" Impressions by Platform Position"
    ).update_layout(template="plotly_dark", title_font_size=24)

    ctr_fig = px.bar(
        position, x="platform_position", y="ctr",
        color="ctr", color_continuous_scale="Turbo",
        title=" CTR by Platform Position (%)"
    ).update_layout(template="plotly_dark", title_font_size=24)

    conversion_fig = px.bar(
        position, x="platform_position", y="conversion_rate",
        color="conversion_rate", color_continuous_scale="Plasma",
        title=" Conversion Rate (%) by Platform Position"
    ).update_layout(template="plotly_dark", title_font_size=24)

    cpl_fig = px.bar(
        position, x="platform_position", y="cost_per_lead",
        color="cost_per_lead", color_continuous_scale="Bluered",
        title=" Cost Per Lead (CPL) by Platform Position"
    ).update_layout(template="plotly_dark", title_font_size=24)


    highest_impressions_pos = position.loc[position["impressions"].idxmax(), "platform_position"]
    highest_ctr_pos = position.loc[position["ctr"].idxmax(), "platform_position"]
    highest_conversion_pos = position.loc[position["conversion_rate"].idxmax(), "platform_position"]

    lowest_cpl_pos = None
    if position["cost_per_lead"].notna().any():
        lowest_cpl_pos = position.loc[position["cost_per_lead"].idxmin(), "platform_position"]

    summary = f"""
###  Position Performance Summary

- **Highest Impressions:** `{highest_impressions_pos}`  
- **Highest CTR:** `{highest_ctr_pos}`  
- **Highest Conversion Rate:** `{highest_conversion_pos}`  
- **Best ROI (Lowest CPL):** `{lowest_cpl_pos if lowest_cpl_pos else "No leads generated"}`  
"""

    return {
        "table": position,
        "impressions_chart": impressions_fig,
        "ctr_chart": ctr_fig,
        "conversion_chart": conversion_fig,
        "cpl_chart": cpl_fig,
        "summary_text": summary
    }

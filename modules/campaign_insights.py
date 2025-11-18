import pandas as pd
import numpy as np
import plotly.express as px


def compute_campaign_lead_performance(df):
    df = df.copy()

    # Required columns
    required = ["fb_campaign_id", "leads", "impressions", "clicks", "spend"]
    for col in required:
        if col not in df.columns:
            df[col] = 0

    # Clean numerics
    for col in ["leads", "impressions", "clicks", "spend"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    df["fb_campaign_id"] = df["fb_campaign_id"].astype(str)

    # Aggregate by campaign
    camp = df.groupby("fb_campaign_id", as_index=False).agg({
        "leads": "sum",
        "impressions": "sum",
        "clicks": "sum",
        "spend": "sum"
    })

    # KPIs
    camp["ctr"] = np.where(camp["impressions"] > 0,
                           (camp["clicks"] / camp["impressions"]) * 100, 0)

    camp["conversion_rate"] = np.where(camp["clicks"] > 0,
                                       (camp["leads"] / camp["clicks"]) * 100, 0)

    camp["leads_per_1000_impr"] = np.where(camp["impressions"] > 0,
                                           (camp["leads"] / camp["impressions"]) * 1000, 0)

    camp["cpl"] = np.where(camp["leads"] > 0,
                           camp["spend"] / camp["leads"], np.nan)

   
    # Leads Chart (Gradient)
    leads_chart = px.bar(
        camp,
        x="fb_campaign_id",
        y="leads",
        title="Total Leads by Campaign",
        text="leads",
        color="leads",
        color_continuous_scale="Viridis"
    )
    leads_chart.update_layout(
        template="plotly_dark",
        title_font_size=24,
        xaxis_title="Campaign ID",
        yaxis_title="Total Leads",
    )

    # Cost Per Lead Chart (CPL)
    cpl_chart = px.bar(
        camp,
        x="fb_campaign_id",
        y="cpl",
        title="Cost Per Lead (CPL) by Campaign",
        color="cpl",
        color_continuous_scale="Plasma",
    )
    cpl_chart.update_layout(
        template="plotly_dark",
        title_font_size=24,
        xaxis_title="Campaign ID",
        yaxis_title="CPL",
    )

    # Conversion Rate Chart
    conv_chart = px.bar(
        camp,
        x="fb_campaign_id",
        y="conversion_rate",
        title="Conversion Rate (%) by Campaign",
        color="conversion_rate",
        color_continuous_scale="Turbo",
    )
    conv_chart.update_layout(
        template="plotly_dark",
        title_font_size=24,
        xaxis_title="Campaign ID",
        yaxis_title="Conversion Rate (%)",
    )


    top_leads_campaign = camp.loc[camp["leads"].idxmax(), "fb_campaign_id"]
    top_leads_value = int(camp["leads"].max())

    best_cpl_campaign = None
    if camp["cpl"].notna().any():
        best_cpl_campaign = camp.loc[camp["cpl"].idxmin(), "fb_campaign_id"]

    summary = f"""
### Campaign Performance Summary

- **Top Lead Campaign:** `{top_leads_campaign}`  
  - Total Leads: **{top_leads_value}**

- **Best CPL Campaign:** `{best_cpl_campaign if best_cpl_campaign else "No leads yet"}`  
"""

    return {
        "table": camp,
        "leads_chart": leads_chart,
        "cpl_chart": cpl_chart,
        "conversion_chart": conv_chart,
        "summary_text": summary
    }

import pandas as pd
from prophet import Prophet
import plotly.express as px
import plotly.graph_objects as go


def compute_future_predictions(monthly_df, periods=1):
    """
    Input: monthly_df from your monthly insights module
           must contain columns ['month', 'spend']
    
    Output: Forecasted next months + chart + summary
    """

    # Make a copy
    df = monthly_df.copy()

    # Prophet requires columns: ds = date, y = value
    df_prophet = df.rename(columns={"month": "ds", "spend": "y"})
    df_prophet["ds"] = pd.to_datetime(df_prophet["ds"])

    # Initialize Prophet model
    model = Prophet(
        yearly_seasonality=True,
        weekly_seasonality=False,
        daily_seasonality=False
    )

    # Fit model
    model.fit(df_prophet)

    # Generate future periods (1 next month)
    future = model.make_future_dataframe(periods=periods, freq="M")

    # Forecast
    forecast = model.predict(future)

    # Extract only future predictions
    future_forecast = forecast[["ds", "yhat", "yhat_lower", "yhat_upper"]].tail(periods)

    # ---------- Plotly Chart ----------
    fig = go.Figure()

    # Actual historical spend
    fig.add_trace(go.Scatter(
        x=df_prophet["ds"],
        y=df_prophet["y"],
        mode="lines+markers",
        name="Historical Spend",
        line=dict(color="cyan", width=3)
    ))

    # Prediction line
    fig.add_trace(go.Scatter(
        x=forecast["ds"],
        y=forecast["yhat"],
        mode="lines",
        name="Predicted Spend",
        line=dict(color="orange", width=3, dash="dash")
    ))

    # Confidence interval
    fig.add_trace(go.Scatter(
        x=forecast["ds"],
        y=forecast["yhat_upper"],
        mode="lines",
        line=dict(width=0),
        showlegend=False
    ))

    fig.add_trace(go.Scatter(
        x=forecast["ds"],
        y=forecast["yhat_lower"],
        mode="lines",
        line=dict(width=0),
        fill="tonexty",
        name="Confidence Interval",
        fillcolor="rgba(255,165,0,0.2)"
    ))

    fig.update_layout(
        template="plotly_dark",
        title="📈 Future Spend Forecast (Prophet Model)",
        title_font_size=24,
        xaxis_title="Month",
        yaxis_title="Spend",
        legend_title="Legend"
    )

    # Summary text
    next_month = future_forecast.iloc[0]["ds"].strftime("%B %Y")
    predicted_value = future_forecast.iloc[0]["yhat"]

    summary = f"""
### 🔮 Forecast Summary  
- **Next Month Predicted Spend ({next_month}):** `{predicted_value:,.2f}`  
- **Confidence Range:** `{future_forecast.iloc[0]['yhat_lower']:,.2f}` → `{future_forecast.iloc[0]['yhat_upper']:,.2f}`  

*Model: Facebook Prophet (industry standard for time-series forecasting).*
"""

    return {
        "forecast_table": future_forecast,
        "forecast_chart": fig,
        "summary_text": summary
    }

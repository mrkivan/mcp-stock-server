from fastmcp import FastMCP
from dotenv import load_dotenv
import requests
import logging
import os
from datetime import datetime, timedelta
from typing import Dict, Any

MCP_SERVER_NAME = "financial-tools"
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(MCP_SERVER_NAME)
load_dotenv()

# Debug API key loading (masked for security)
finnhub_key = os.getenv("FINNHUB_API_KEY")
twelve_data_key = os.getenv("TWELVE_DATA_API_KEY")
if not finnhub_key:
    logger.error("❌ FINNHUB_API_KEY is missing! Check your .env file.")
    raise ValueError("FINNHUB_API_KEY not found in environment. Add it to .env.")
if not twelve_data_key:
    logger.error("❌ TWELVE_DATA_API_KEY is missing! Check your .env file.")
    raise ValueError("TWELVE_DATA_API_KEY not found in environment. Add it to .env.")
logger.info(f"✅ API keys loaded (Finnhub last 3: {finnhub_key[-3:]} | TwelveData last 3: {twelve_data_key[-3:]})")

app = FastMCP(MCP_SERVER_NAME)


@app.tool(name="fetch_finnhub_quote", description="Fetch real-time stock quote from Finnhub.")
def fetch_finnhub_quote(symbol: str):
    """Fetch real-time stock quote from Finnhub."""
    logger.info(f"Fetching Finnhub quote for {symbol}")
    url = f"https://finnhub.io/api/v1/quote?symbol={symbol}&token={finnhub_key}"
    try:
        res = requests.get(url)
        res.raise_for_status()
        return res.json()  # Return dict directly
    except requests.exceptions.RequestException as e:
        logger.error(f"Finnhub API error for {symbol}: {e}")
        return {"error": f"Failed to fetch quote: {str(e)}"}


@app.tool(name="fetch_twelve_data_history",
          description="Fetch and summarize historical daily data for a symbol from Twelve Data (returns compact stats only).")
def fetch_twelve_data_history(symbol: str, months: str = "3"):
    """Fetch historical daily data for a symbol from Twelve Data and return a compact summary (start/end prices, peak, low, etc.)."""
    try:
        months_int = int(months)
    except ValueError:
        return {"error": "months must be a valid integer string"}

    if months_int < 1 or months_int > 12:
        return {"error": "months must be between 1 and 12"}

    logger.info(f"Fetching Twelve Data history for {symbol} ({months_int} months)")
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=30 * months_int)
    # Format dates as YYYY-MM-DD (Twelve Data expects this)
    start_str = start_date.strftime("%Y-%m-%d")
    end_str = end_date.strftime("%Y-%m-%d")
    url = (
        "https://api.twelvedata.com/time_series?"
        f"symbol={symbol}&interval=1day"
        f"&start_date={start_str}&end_date={end_str}"
        f"&apikey={twelve_data_key}&format=JSON"
    )
    try:
        res = requests.get(url)
        if res.status_code == 200:
            data: Dict[str, Any] = res.json()
            values = data.get('values', [])
            if not values:
                return {"error": "No historical data available for the period"}

            logger.info(f"Successfully fetched {len(values)} data points for {symbol}")

            # Process to compact summary (avoids sending raw large list to LLM)
            # Assume 'values' is list of dicts like [{'datetime': '...', 'open': 100.0, 'high': 105.0, 'low': 95.0, 'close': 102.0, ...}]
            # Sort by datetime descending (Twelve Data often returns newest first)
            values_sorted = sorted(values, key=lambda x: x.get('datetime', ''), reverse=True)

            # Get oldest (start) and newest (end) closes
            start_close = float(values_sorted[-1].get('close', 0)) if values_sorted else 0.0
            end_close = float(values_sorted[0].get('close', 0)) if values_sorted else 0.0

            # Compute peak high and min low across period
            highs = [float(v.get('high', 0.0)) for v in values_sorted]
            lows = [float(v.get('low', 0.0)) for v in values_sorted]
            peak_high = max(highs) if highs else 0.0
            min_low = min(lows) if lows else 0.0

            # Optional: % change
            change_pct = ((end_close - start_close) / start_close * 100) if start_close != 0.0 else 0.0

            summary = {
                "period_months": months_int,
                "start_date": values_sorted[-1].get('datetime', 'N/A')[:10],  # YYYY-MM-DD
                "end_date": values_sorted[0].get('datetime', 'N/A')[:10],
                "start_price": round(float(start_close), 2),
                "end_price": round(float(end_close), 2),
                "peak_high": round(float(peak_high), 2),
                "min_low": round(float(min_low), 2),
                "change_pct": round(float(change_pct), 2),
                "data_points": len(values_sorted)
            }
            return summary
        else:
            logger.error(f"TwelveData API error for {symbol}: {res.status_code}")
            return {"error": f"TwelveData API error: {res.status_code}", "body": res.text[:200]}
    except requests.exceptions.RequestException as e:
        logger.error(f"TwelveData request error for {symbol}: {e}")
        return {"error": f"Failed to fetch history: {str(e)}"}
    except (ValueError, KeyError, IndexError) as e:
        logger.error(f"Data processing error for {symbol}: {e}")
        return {"error": f"Failed to process historical data: {str(e)}"}

if __name__ == "__main__":
    # FIXED: Use "http" transport for full MCP support (POST/GET)
    app.run(transport="sse", host="127.0.0.1", port=8000, path="/mcp")

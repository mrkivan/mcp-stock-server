from fastmcp import FastMCP
from dotenv import load_dotenv
import requests
import logging
import os
from datetime import datetime, timedelta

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

@app.tool(name="fetch_twelve_data_history", description="Fetch historical daily data for a symbol from Twelve Data.")
def fetch_twelve_data_history(symbol: str, months: int = 3):
    """Fetch historical daily data for a symbol from Twelve Data."""
    if months < 1 or months > 12:
        return {"error": "months must be between 1 and 12"}
    logger.info(f"Fetching Twelve Data history for {symbol} ({months} months)")
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=30 * months)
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
            data = res.json()
            logger.info(f"Successfully fetched {len(data.get('values', []))} data points for {symbol}")
            return data
        else:
            logger.error(f"TwelveData API error for {symbol}: {res.status_code}")
            return {"error": f"TwelveData API error: {res.status_code}", "body": res.text[:200]}
    except requests.exceptions.RequestException as e:
        logger.error(f"TwelveData request error for {symbol}: {e}")
        return {"error": f"Failed to fetch history: {str(e)}"}

if __name__ == "__main__":
    # FIXED: Use "http" transport for full MCP support (POST/GET)
    app.run(transport="sse", host="127.0.0.1", port=8000, path="/mcp")
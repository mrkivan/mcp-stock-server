from fastmcp import FastMCP
import requests, os
from datetime import datetime, timedelta

FINNHUB_API_KEY = os.getenv("FINNHUB_API_KEY")
TWELVE_DATA_API_KEY = os.getenv("TWELVEDATA_API_KEY")

app = FastMCP("My Stock Tools")

@app.tool()
def fetch_finnhub_quote(symbol: str):
    """Fetch real-time stock quote from Finnhub."""
    url = f"https://finnhub.io/api/v1/quote?symbol={symbol}&token={FINNHUB_API_KEY}"
    res = requests.get(url)
    res.raise_for_status()
    return res.json()


@app.tool()
def fetch_twelve_data_history(symbol: str, months: int = 3):
    """Fetch historical daily data for a symbol from Twelve Data (max 12 months for free tier)."""
    if months < 1 or months > 12:
        return {"error": "months must be between 1 and 12"}

    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=30 * months)

    url = (
        "https://api.twelvedata.com/time_series?"
        f"symbol={symbol}&interval=1day"
        f"&start_date={start_date}&end_date={end_date}"
        f"&apikey={TWELVE_DATA_API_KEY}&format=JSON"
    )

    print(f"📈 Fetching TwelveData history for {symbol} ({months} months)")
    print(f"🔗 URL: {url}")

    res = requests.get(url)
    if res.status_code == 200:
        data = res.json()
        count = len(data.get("values", []))
        print(f"✅ SUCCESS: {count} records fetched for {symbol}")
        return data
    else:
        error = {
            "error": f"TwelveData API error: {res.status_code}",
            "body": res.text[:200],
        }
        print(f"❌ ERROR: {error}")
        return error


if __name__ == "__main__":
    app.run(transport="http", host="127.0.0.1", port=8000, path="/mcp")

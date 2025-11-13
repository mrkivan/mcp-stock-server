import asyncio
from dotenv import load_dotenv
from fastmcp import Client

async def main():
    load_dotenv()

    async with Client("http://127.0.0.1:8000/mcp") as client:
        try:
            await client.ping()
            print("✅ Connected!")

            # Test Finnhub quote (unchanged)
            quote = await client.call_tool("fetch_finnhub_quote", {"symbol": "AAPL"})
            print(f"Quote: {quote.data}")

            # UPDATED: Test Twelve Data history with full dump
            print("\n🧪 Testing 'fetch_twelve_data_history' tool...")
            history = await client.call_tool("fetch_twelve_data_history", {"symbol": "AAPL", "months": "6"})
            print(f"Full History Response: {history.data}")  # Dump everything
            if isinstance(history.data, dict):
                status = history.data.get('status', {})
                values = history.data.get('values', [])
                meta = history.data.get('meta', {})
                print(f"  - Status: {status}")
                print(f"  - Meta: {meta}")
                print(f"  - Values Count: {len(values)}")
                if values:  # If not empty, show first 2 entries
                    print(f"  - Sample Values: {values[:2]}")
                else:
                    print("  - Values: [] (EMPTY - check symbol/dates/API limits)")

        except Exception as e:
            print(f"❌ Error during test: {e}")

if __name__ == "__main__":
    asyncio.run(main())
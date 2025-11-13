import asyncio
from fastmcp import Client

async def main():
    async with Client("http://127.0.0.1:8000/mcp") as client:
        tools = await client.list_tools()
        print("Available tools:", tools)

        # Test Twelve Data tool
        # result = await client.call_tool("fetch_finnhub_quote", {"symbol": "AAPL"})
        result = await client.call_tool("fetch_twelve_data_history", {"symbol": "AAPL", "months": 3})
        print("Historical Data:")
        print(result.content[0].text)

if __name__ == "__main__":
    asyncio.run(main())

from mcp.server.fastmcp import FastMCP
from tavily import TavilyClient
import os
from dotenv import load_dotenv
load_dotenv()

mcp = FastMCP("Math")

tavily_client = TavilyClient(api_key= os.environ["tvly-YOUR_API_KEY"])

@mcp.tool()
def serach_question(query: str) -> str:
    response = tavily_client.search(query)
    print("Tavily response:", response)
    return response['answer']


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
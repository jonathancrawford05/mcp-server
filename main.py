from mcp.server.fastmcp import FastMCP
from dotenv import load_dotenv
import httpx
import json
import os
from bs4 import BeautifulSoup
load_dotenv()

mcp = FastMCP("docs")

USER_AGENT = "docs-app/1.0"
SERPER_URL = "https://google.serper.dev/search"

docs_urls = {
    "langchain": "python.langchain.com/docs",
    "llama-index": "docs.llamaindex.ai/en/stable",
    "openai": "platform.openai.com/docs",
    "mcp": "modelcontextprotocol.io"
}

async def search_web(query: str) -> dict | None:
    payload = json.dumps({"q": query, "num": 2})
    headers = {
        "X-API-KEY": os.getenv("SERPER_API_KEY"),
        "Content-Type": "application/json",
    }

    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(
                SERPER_URL, headers=headers, data=payload, timeout=30.0
            )
            response.raise_for_status()
            return response.json()
        except httpx.TimeoutException:
            return {"organic": []}
        except httpx.HTTPStatusError as e:
            print(f"HTTP error occurred: {e}")
            return {"organic": []}
  
async def fetch_url(url: str) -> str:
    async with httpx.AsyncClient(headers={"User-Agent": USER_AGENT}) as client:
        try:
            response = await client.get(url, timeout=30.0)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "html.parser")
            
            # Try to extract main content and remove navigation, sidebars, etc.
            main_content = soup.find("main") or soup.find("article") or soup.find("div", class_="content")
            
            if main_content:
                text = main_content.get_text(separator="\n", strip=True)
            else:
                text = soup.get_text(separator="\n", strip=True)
                
            # Limit content length if it's too large
            if len(text) > 8000:
                text = text[:8000] + "... [content truncated]"
                
            return text
        except httpx.TimeoutException:
            return "Timeout error when fetching the URL"
        except httpx.HTTPStatusError as e:
            return f"HTTP error occurred: {e}"

@mcp.tool()
async def get_docs(query: str, library: str) -> str:
    """
    Search the latest docs for a given query and library.
    Supports langchain, openai, mcp and llama-index.

    Args:
        query: The query to search for (e.g. "Chroma DB")
        library: The library to search in (e.g. "langchain")

    Returns:
        Text from the docs
    """
    if library not in docs_urls:
        raise ValueError(f"Library {library} not supported by this tool. Supported libraries: {', '.join(docs_urls.keys())}")

    query = f"site:{docs_urls[library]} {query}"
    results = await search_web(query)

    if not results or len(results.get("organic", [])) == 0:
        return "No results found"

    combined_text = ""
    for i, result in enumerate(results["organic"]):
        url = result["link"]
        title = result.get("title", "No title")

        # Add separator between results
        if i > 0:
            combined_text += "\n\n" + "="*50 + "\n\n"

        combined_text += f"Source: {title}\nURL: {url}\n\n"
        page_content = await fetch_url(url)
        combined_text += page_content

    return combined_text


@mcp.tool()
async def web_research(url: str, query: str) -> str:
    """
    Perform web research on a user-provided URL using web search.
    This tool allows searching any website or domain without predefined restrictions.

    Args:
        url: The URL or domain to search within (e.g. "example.com" or "docs.example.com/guide")
        query: The research query to search for (e.g. "API authentication")

    Returns:
        Combined text from the search results with source information
    """
    # Clean the URL - remove protocol if present
    cleaned_url = url.replace("https://", "").replace("http://", "").strip("/")

    # Construct the site-specific search query
    search_query = f"site:{cleaned_url} {query}"
    results = await search_web(search_query)

    if not results or len(results.get("organic", [])) == 0:
        return f"No results found for query '{query}' on site '{cleaned_url}'"

    combined_text = f"Research Results for: {query}\nSearching within: {cleaned_url}\n\n"
    combined_text += "="*50 + "\n\n"

    for i, result in enumerate(results["organic"]):
        result_url = result["link"]
        title = result.get("title", "No title")
        snippet = result.get("snippet", "")

        # Add separator between results
        if i > 0:
            combined_text += "\n\n" + "="*50 + "\n\n"

        combined_text += f"Result {i+1}: {title}\n"
        combined_text += f"URL: {result_url}\n"
        if snippet:
            combined_text += f"Snippet: {snippet}\n"
        combined_text += "\n"

        # Fetch the full page content
        page_content = await fetch_url(result_url)
        combined_text += page_content

    return combined_text


if __name__ == "__main__":
    mcp.run(transport="stdio")

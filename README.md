# FastMCP Documentation Server

A Model Context Protocol (MCP) server that provides intelligent documentation search capabilities for popular development libraries using the Serper API.

## Overview

This FastMCP server enables AI assistants to search and retrieve documentation from various sources. It provides two main capabilities:
1. **Predefined Documentation Search**: Quick access to popular libraries (Langchain, OpenAI, MCP, Llama-Index)
2. **Flexible Web Research**: Search any website or domain by providing a custom URL

The server uses the Serper API for web searches and intelligently extracts relevant content from documentation pages.

## Features

- **Multi-Library Support**: Search documentation for Langchain, OpenAI, MCP, and Llama-Index
- **Flexible Web Research**: Search any website or domain with custom user-provided URLs
- **Smart Content Extraction**: Uses BeautifulSoup to extract main content while filtering out navigation and sidebars
- **Async Operations**: Built with async/await for efficient concurrent requests
- **Content Limiting**: Automatically truncates large responses to prevent overwhelming output
- **Error Handling**: Gracefully handles HTTP errors, timeouts, and missing content

## Requirements

- **Python**: >= 3.11.9
- **uv**: Modern Python package manager
- **API Key**: Serper API key for web searches

### Dependencies

Dependencies are managed via `pyproject.toml` and automatically installed with uv:
- `beautifulsoup4` >= 4.13.4
- `httpx` >= 0.28.1
- `mcp[cli]` >= 1.9.0
- `python-dotenv` >= 1.1.0

## Installation

1. **Clone the repository and navigate to the project directory:**
   ```bash
   cd ~/projects/claude-mcp/mcp-server
   ```

2. **Ensure Python 3.11.9+ is installed:**
   ```bash
   python --version
   ```

3. **Install uv (if not already installed):**
   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

4. **Install dependencies:**
   ```bash
   uv sync
   ```

5. **Configure environment variables:**
   ```bash
   cp example_env .env
   ```
   Then edit `.env` and add your Serper API key:
   ```
   SERPER_API_KEY=your_actual_api_key_here
   ```

## Usage

### Option 1: Using the Startup Script (Recommended)

The easiest way to start the server:

```bash
./start_mcp.sh
```

This script automatically:
- Navigates to the correct directory
- Activates the virtual environment
- Starts the MCP development server
- Provides helpful error messages if something goes wrong

### Option 2: Manual Startup

```bash
# Activate the virtual environment
source .venv/bin/activate

# Start the MCP development server
mcp dev main.py
```

### Option 3: Direct Execution with uv

```bash
uv run mcp dev main.py
```

## Supported Libraries

The server currently supports documentation searches for:

| Library | Documentation URL |
|---------|-------------------|
| `langchain` | python.langchain.com/docs |
| `llama-index` | docs.llamaindex.ai/en/stable |
| `openai` | platform.openai.com/docs |
| `mcp` | modelcontextprotocol.io |

## API Reference

### `get_docs(query: str, library: str) -> str`

Search documentation for a specific query within a supported library.

**Parameters:**
- `query` (str): The search query (e.g., "Chroma DB", "embeddings", "streaming")
- `library` (str): The library to search in. Must be one of: `langchain`, `openai`, `mcp`, `llama-index`

**Returns:**
- `str`: Formatted text containing relevant documentation with source URLs

**Example:**
```python
result = await get_docs("Chroma DB", "langchain")
```

**Raises:**
- `ValueError`: If the specified library is not supported

---

### `web_research(url: str, query: str) -> str`

Perform web research on any user-provided URL using web search. This tool is not limited to predefined documentation sites and allows flexible research across any domain.

**Parameters:**
- `url` (str): The URL or domain to search within (e.g., "docs.python.org", "github.com/anthropics", "example.com/docs")
- `query` (str): The research query to search for (e.g., "API authentication", "getting started")

**Returns:**
- `str`: Combined text from search results including source information, snippets, and full page content

**Example:**
```python
result = await web_research("docs.python.org", "async await")
```

**Features:**
- Accepts any URL or domain (not restricted to predefined list)
- Automatically cleans URLs (removes http/https protocols)
- Returns top 2 most relevant results with full content
- Includes result snippets for quick context
- Numbered results for easy reference

## How It Works

### get_docs Tool

1. **Query Construction**: Combines your query with the library's documentation site URL
2. **Web Search**: Uses Serper API to find the top 2 most relevant documentation pages
3. **Content Fetching**: Retrieves the full HTML content of each result
4. **Content Extraction**: Uses BeautifulSoup to extract main content, filtering out navigation and sidebars
5. **Response Formatting**: Combines results with clear source attribution and separators

### web_research Tool

1. **URL Cleaning**: Normalizes user-provided URLs by removing protocols and trailing slashes
2. **Site-Scoped Search**: Constructs a site-specific query (site:domain.com query)
3. **Web Search**: Uses Serper API to find the top 2 most relevant pages within the specified domain
4. **Content Fetching**: Retrieves full HTML content with result snippets for quick context
5. **Response Formatting**: Returns numbered results with titles, URLs, snippets, and full page content

## Configuration

### Environment Variables

- `SERPER_API_KEY`: Your API key for the Serper search service (required)

### Customization

You can modify these settings in `main.py`:

- `USER_AGENT`: HTTP user agent string (default: "docs-app/1.0")
- `SERPER_URL`: Serper API endpoint
- `docs_urls`: Dictionary mapping library names to their documentation URLs
- Content length limit: Maximum 8000 characters per page (can be adjusted)
- Number of results: Currently fetches top 2 results (adjustable in `search_web` function)

## Error Handling

The server includes comprehensive error handling:

- **HTTP Errors**: Caught and reported with status information
- **Timeouts**: 30-second timeout for all HTTP requests
- **No Results**: Returns "No results found" if search yields no results
- **Unsupported Library**: Raises `ValueError` with list of supported libraries
- **Content Extraction**: Falls back to full page text if main content can't be identified

## Limitations

- **Predefined Library Coverage**: The `get_docs` tool supports only four libraries (Langchain, OpenAI, MCP, Llama-Index), but `web_research` allows searching any domain
- **Content Length**: Responses are limited to 8000 characters per page to prevent overwhelming output
- **Search Results**: Returns only the top 2 most relevant pages per query
- **Website Structure**: Content extraction may vary based on documentation site structure
- **Rate Limits**: Subject to Serper API rate limits and quota

## Future Improvements

- [ ] Add support for additional documentation sources
- [ ] Implement intelligent caching to reduce API calls
- [ ] Add configuration file for easy customization
- [ ] Improve content extraction for various documentation formats
- [ ] Add support for searching across multiple libraries simultaneously
- [ ] Implement rate limiting and request throttling
- [ ] Add logging for debugging and monitoring
- [ ] Support for local documentation sources

## Project Structure

```
mcp-server/
├── main.py           # Main server implementation
├── pyproject.toml    # Project configuration and dependencies
├── uv.lock          # Locked dependency versions
├── .python-version  # Python version specification
├── .env             # Environment variables (not in git)
├── example_env      # Example environment file
├── start_mcp.sh     # Startup script
├── .venv/           # Virtual environment (created by uv)
└── README.md        # This file
```

## Troubleshooting

### Virtual Environment Issues

If you encounter virtual environment errors:

```bash
# Remove existing virtual environment
rm -rf .venv

# Recreate with uv
uv sync
```

### Import Errors

If you see import errors, ensure all dependencies are installed:

```bash
uv sync --reinstall
```

### Serper API Issues

If searches aren't working:
1. Verify your `.env` file exists and contains `SERPER_API_KEY`
2. Check that your API key is valid
3. Ensure you have API credits remaining

## License

This project is licensed under the MIT License.

## Acknowledgments

- **FastMCP**: For providing an excellent framework for building MCP servers
- **Serper**: For providing the web search API
- **httpx**: For modern async HTTP client capabilities
- **BeautifulSoup**: For robust HTML parsing and content extraction

## Contributing

Contributions are welcome! Feel free to submit issues or pull requests to improve the server.

---

For questions or issues, please open an issue on the project repository.

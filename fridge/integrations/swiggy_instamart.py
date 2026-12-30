
"""
Swiggy Instamart MCP integration.
OAuth authentication and product tools will be added next.
"""

SWIGGY_MCP_URL = "https://mcp.swiggy.com/im"


def get_connection_status():
    return {
        "platform": "Swiggy Instamart",
        "mcp_endpoint": SWIGGY_MCP_URL,
        "integration": "MCP",
        "authentication": "OAuth 2.1 with PKCE",
        "status": "NOT_AUTHENTICATED"
    }


if __name__ == "__main__":
    print(get_connection_status())

from mcp_server.server import mcp


if __name__ == "__main__":
    # Stdio transport must keep stdout clean for MCP protocol frames.
    # Disable banner and reduce logs to avoid client-side tool discovery issues.
    mcp.run(show_banner=False, log_level="ERROR")

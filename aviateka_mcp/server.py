"""Aviateka MCP server: open aircraft-design tools, workflows, gaps, benchmarks, validation matrix, glossary and calculators (RU/EN).

Run (stdio, for Claude Desktop and other MCP clients):   aviateka-mcp          (or: python -m aviateka_mcp)
Run (HTTP, streamable):                                   aviateka-mcp --http [--port 8000]
Works with the official MCP Python SDK 1.x (FastMCP) and 2.x (MCPServer)."""
import json, os, re, sys

import os

try:
    from . import calc
except ImportError:                     # run as a plain script: python server.py
    import calc

from techteka.server import create

server, main = create(os.path.dirname(os.path.abspath(__file__)), calc)

if __name__ == "__main__":
    main()

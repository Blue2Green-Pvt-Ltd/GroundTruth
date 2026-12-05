"""Launcher for MCP clients (Claude Desktop, Amber): python <repo>/run_mcp.py"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from groundtruth.mcp_server import main  # noqa: E402

main()

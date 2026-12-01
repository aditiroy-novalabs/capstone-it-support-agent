"""Start one configured local fixture-backed FastMCP server."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


CODE_ROOT = Path(__file__).resolve().parents[1]
SERVERS = {
	"salesforce": CODE_ROOT / "mcp" / "servers" / "salesforce_server.py",
	"erp": CODE_ROOT / "mcp" / "servers" / "erp_server.py",
	"hrms": CODE_ROOT / "mcp" / "servers" / "hrms_server.py",
}


def main() -> None:
	parser = argparse.ArgumentParser()
	parser.add_argument("server", choices=sorted(SERVERS))
	arguments = parser.parse_args()
	subprocess.run([sys.executable, str(SERVERS[arguments.server])], cwd=CODE_ROOT, check=True)


if __name__ == "__main__":
	main()
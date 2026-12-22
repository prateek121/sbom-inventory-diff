"""Read-only local MCP server. Operators choose all inputs at launch."""
import argparse
import json
from pathlib import Path
from typing import Any

from .tool import compare


def summary(args):
    def read(path):
        return json.loads(path.read_text(encoding="utf-8-sig"))

    changes = compare(read(args.before), read(args.after))
    return {"added": len(changes["added"]), "removed": len(changes["removed"]),
            "review_required": any(changes.values())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    try:
        from mcp.server.fastmcp import FastMCP
        from mcp.types import ToolAnnotations
    except ImportError:
        parser.error("Install the mcp extra with Python 3.10 or newer")

    server = FastMCP("sbom-inventory-diff")

    @server.tool(annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False,
                                             idempotentHint=True, openWorldHint=False))
    def compare_sbom_inventories() -> dict[str, Any]:
        """Count added and removed component records between configured inventories. A version change counts on both sides."""
        try:
            return summary(args)
        except (OSError, ValueError, KeyError, TypeError, RecursionError):
            raise ValueError("Check the configured inputs locally with sbom-inventory-diff") from None

    server.run(transport="stdio")

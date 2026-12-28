"""Exercise one installed MCP server as its configured synthetic input changes."""
import asyncio
import json
from pathlib import Path
import shutil
import tempfile

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def check(client, required):
    """None means the input cannot be evaluated. A boolean expects a valid review."""
    response = await client.call_tool("compare_sbom_inventories", {})
    assert "PRIVATE-MARKER" not in str(response)
    if required is None:
        assert response.isError is True
        assert response.structuredContent is None
        return
    assert response.isError is False
    data = response.structuredContent
    assert data == json.loads(response.content[0].text)
    assert data["review_required"] is required
    return data


async def exercise(folder):
    target = folder / "PRIVATE-MARKER.json"
    examples = Path(__file__).resolve().parent / "examples"
    before = examples / "before.json"
    args = [str(before), str(target)]
    command = shutil.which("sbom-inventory-diff-mcp")
    if command is None:
        raise RuntimeError("Install sbom-inventory-diff[mcp] and activate the environment")
    params = StdioServerParameters(command=str(Path(command).absolute()), args=args, cwd=folder)
    async with stdio_client(params) as (reader, writer):
        async with ClientSession(reader, writer) as client:
            await client.initialize()
            tools = (await client.list_tools()).tools
            assert len(tools) == 1 and tools[0].name == "compare_sbom_inventories"
            assert tools[0].annotations.readOnlyHint
            assert not tools[0].inputSchema.get("properties")

            await check(client, None)  # Missing file at startup.
            target.write_bytes(before.read_bytes())
            report = await check(client, False)
            assert report["added"] == report["removed"] == 0

            # A bad update must never reuse the preceding clean result.
            target.write_text("{", encoding="utf-8")
            await check(client, None)
            target.write_bytes((examples / "after.json").read_bytes())
            report = await check(client, True)
            assert report["added"] == 1 and report["removed"] == 0
            print(report)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="MCP smoke ") as tmp:
        asyncio.run(exercise(Path(tmp).resolve()))

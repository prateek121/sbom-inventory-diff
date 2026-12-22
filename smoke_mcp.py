"""Exercise the installed extra using an independent stdio client from this checkout."""
import asyncio
import json

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def exercise(args, invalid=False):
    params = StdioServerParameters(command="sbom-inventory-diff-mcp", args=args)
    async with stdio_client(params) as (reader, writer):
        async with ClientSession(reader, writer) as client:
            await client.initialize()
            tools = (await client.list_tools()).tools
            assert len(tools) == 1 and tools[0].name == "compare_sbom_inventories"
            assert tools[0].annotations.readOnlyHint
            assert not tools[0].inputSchema.get("properties")
            response = await client.call_tool(tools[0].name, {})
            assert response.isError == invalid
            assert "PRIVATE-MARKER" not in str(response)
            if not invalid:
                data = json.loads(response.content[0].text)
                assert response.structuredContent == data
                assert data["review_required"]
                assert data["added"] == 1 and data["removed"] == 0
                print(data)


if __name__ == "__main__":
    inputs = ["examples/before.json", "examples/after.json"]
    asyncio.run(exercise(inputs))
    asyncio.run(exercise(["PRIVATE-MARKER"] + inputs[1:], invalid=True))

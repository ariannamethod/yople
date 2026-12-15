"""Actual MCP SDK calls to the shipped stdio process, independent of native-client proof."""
import json
from pathlib import Path
import sys
import unittest

from mcp import ClientSession, StdioServerParameters, stdio_client

DIST = Path(__file__).resolve().parents[1] / "dist"


class StdioExports(unittest.IsolatedAsyncioTestCase):
    async def test_six_kinds_three_formats_and_recovery(self):
        library = json.loads((DIST / "library.json").read_bytes())
        params = StdioServerParameters(command=sys.executable, args=["-B", str(DIST / "catalog_mcp.py")])
        async with stdio_client(params) as streams, ClientSession(*streams) as client:
            await client.initialize()
            tools = (await client.list_tools()).tools
            tool = next(tool for tool in tools if tool.name == "export_record")
            self.assertTrue(tool.annotations.read_only_hint)
            for kind in ("workflow", "role", "sop", "company", "enterprise", "graph"):
                row = next(row for row in library["records"] if row["kind"] == kind)
                old = await client.call_tool("get_record", {"kind": kind, "id": row["id"]})
                self.assertFalse(old.is_error)
                self.assertEqual(set(old.structured_content), {"kind", "id", "url", "sha256", "data"})
                for format in ("json", "yaml", "md"):
                    result = await client.call_tool("export_record", {"kind": kind, "id": row["id"].lower(), "format": format})
                    self.assertFalse(result.is_error, result)
                    output = result.structured_content
                    self.assertEqual(output["snapshot"], library["snapshot"])
                    self.assertEqual(output["sha256"], row["sha256"])
                    self.assertEqual(output["content"].encode(),
                        (DIST / "exports/v1" / (row["path"][:-5] + "." + format)).read_bytes())
            for arguments in ({"kind": "workflow", "id": "missing", "format": "json"},
                              {"kind": "graph", "id": "harvest-network", "format": "js"}):
                self.assertTrue((await client.call_tool("export_record", arguments)).is_error)
            self.assertFalse((await client.call_tool("get_record", {"kind": "graph", "id": "harvest-network"})).is_error)


if __name__ == "__main__":
    unittest.main()

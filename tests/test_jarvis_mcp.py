import json
import unittest
import main
from jarvis_mcp import connection


class MCPTests(unittest.IsolatedAsyncioTestCase):
    async def test_real_protocol_catalog_and_request(self):
        schemas = [tool['schema'] for tool in main.TOOLS.values()]
        async with connection(schemas) as server:
            tools = await server.list_tools()
            self.assertEqual({tool.name for tool in tools}, set(main.TOOLS))
            result = await server.call_tool('get_system_info', {})
            self.assertFalse(result.is_error)
            payload = json.loads(result.content[0].text)
            self.assertFalse(payload['executed'])
            self.assertEqual(payload['requested'], 'get_system_info')

    async def test_background_catalog_is_restricted(self):
        schemas = [tool['schema'] for name,tool in main.TOOLS.items() if name in main.BACKGROUND_TOOLS]
        async with connection(schemas) as server:
            tools = await server.list_tools()
            self.assertEqual({tool.name for tool in tools}, main.BACKGROUND_TOOLS)


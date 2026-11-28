"""Local MCP action-request bridge. Execution remains in the parent dispatcher."""
import asyncio
import json
import sys
from pathlib import Path
from contextlib import asynccontextmanager
import tempfile


@asynccontextmanager
async def connection(schemas):
    from agents.mcp import MCPServerStdio
    with tempfile.TemporaryDirectory(prefix='jarvis-mcp-') as folder:
        catalog = Path(folder) / 'tools.json'
        catalog.write_text(json.dumps(schemas), encoding='utf-8')
        async with MCPServerStdio(params={'command':sys.executable,
            'args':[str(Path(__file__).resolve()), str(catalog)]}, name='JARVIS',
            client_session_timeout_seconds=20, cache_tools_list=True) as server:
            yield server


async def serve(catalog):
    from mcp.server import Server
    from mcp.server.stdio import stdio_server
    from mcp import types
    from jsonschema import validate
    specs = {s['function']['name']:s['function'] for s in json.loads(Path(catalog).read_text(encoding='utf-8'))}

    async def list_tools(context, params):
        return types.ListToolsResult(tools=[types.Tool(name=name, description=spec.get('description','') +
                ' Request an action; JARVIS executes it after its permission checks.',
                inputSchema=spec['parameters']) for name,spec in specs.items()])

    async def call_tool(context, params):
        name, arguments = params.name, params.arguments
        if name not in specs:
            raise ValueError('Unbekanntes JARVIS-Tool')
        validate(arguments or {}, specs[name]['parameters'])
        return types.CallToolResult(content=[types.TextContent(type='text',text=json.dumps({'requested':name,
            'executed':False,'note':'Execution and real results follow through the JARVIS dispatcher.'}))])

    server = Server('JARVIS', on_list_tools=list_tools, on_call_tool=call_tool)
    async with stdio_server() as (reader,writer):
        await server.run(reader,writer,server.create_initialization_options())


if __name__ == '__main__':
    asyncio.run(serve(sys.argv[1]))

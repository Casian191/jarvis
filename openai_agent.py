"""SDK planner; JARVIS retains execution, permissions and JSON memory."""
import json
import os
import uuid
import time

_definitions = {}


async def saved_definition(client):
    agent_id = os.environ.get('JARVIS_OPENAI_AGENT_ID', '').strip()
    if not agent_id:
        return None
    cached = _definitions.get(agent_id)
    if cached and time.monotonic() - cached[0] < 60:
        return cached[1]
    definition = await client.beta.agents.retrieve(agent_id)
    _definitions[agent_id] = (time.monotonic(), definition)
    return definition


def enabled(ai):
    return ai['provider'] == 'openai' and os.name == 'nt' and os.environ.get('JARVIS_OPENAI_AGENT', 'true').lower() == 'true'


async def next_message(messages, schemas, ai):
    from agents import Agent, FunctionTool, ModelSettings, OpenAIChatCompletionsModel, Runner, RunConfig
    from openai import AsyncOpenAI, APIStatusError
    import httpx

    from jarvis_mcp import connection
    async with connection(schemas) as mcp, AsyncOpenAI(api_key=ai['key'], base_url=ai['base'], timeout=120, max_retries=0) as client:
        try:
            definition = await saved_definition(client)
        except APIStatusError as error:
            from web_runtime import HTTPException
            raise HTTPException(503, 'Sir, der gespeicherte OpenAI-Agent konnte nicht geladen werden (HTTP '+str(error.status_code)+'). API-Key, Projekt und Agent-ID prüfen.') from None
        model = getattr(definition, 'model', None) or ai['chat']
        instructions = (getattr(definition, 'instructions', '') or '') + '\n\nJARVIS-Laufzeitregeln und aktuelle Geräteinformationen:\n' + messages[0]['content']
        agent = Agent(name=getattr(definition, 'name', None) or 'JARVIS', instructions=instructions,
                      model=OpenAIChatCompletionsModel(model=model, openai_client=client),
                      mcp_servers=[mcp], tool_use_behavior='stop_on_first_tool',
                      model_settings=ModelSettings(max_tokens=6000, parallel_tool_calls=False,
                          extra_body={'reasoning_effort': os.environ.get('OPENAI_REASONING_EFFORT', 'medium')}
                          if model.startswith(('gpt-5', 'gpt-6', 'o1', 'o3', 'o4')) else {}))
        try:
            result = await Runner.run(agent, input='Bisheriger Gesprächsverlauf und echte Tool-Ergebnisse als JSON:\n' +
                                      json.dumps(messages[1:], ensure_ascii=False), max_turns=2,
                                      run_config=RunConfig(tracing_disabled=True))
        except APIStatusError as error:
            # Use the same sanitized account/rate-limit messages as the other provider.
            import ai_provider
            from web_runtime import HTTPException
            response = httpx.Response(error.status_code, json={'error': error.body})
            raise HTTPException(429 if error.status_code == 429 else 502,
                                ai_provider.error_message(response, 'OpenAI', 'Agent-Anfrage')) from None
    calls = []
    for response in result.raw_responses:
        for item in response.output:
            if getattr(item, 'type', None) == 'function_call':
                calls.append({'id': getattr(item, 'call_id', None) or uuid.uuid4().hex,
                              'type': 'function', 'function': {'name': item.name, 'arguments': item.arguments}})
    return {'role': 'assistant', 'content': None if calls else str(result.final_output), 'tool_calls': calls}

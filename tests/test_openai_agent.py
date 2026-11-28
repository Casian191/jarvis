import unittest
import os
from types import SimpleNamespace
from unittest.mock import patch, AsyncMock
import openai_agent


class AgentTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        setting = patch.dict(os.environ, {'JARVIS_OPENAI_AGENT_ID':''})
        setting.start()
        self.addCleanup(setting.stop)

    async def test_sdk_requests_action_without_executing_pc(self):
        item = SimpleNamespace(type='function_call', call_id='call1', name='open_app', arguments='{"name":"notepad"}')
        result = SimpleNamespace(raw_responses=[SimpleNamespace(output=[item])], final_output='requested')
        schema = {'function': {'name':'open_app','description':'Open application',
                              'parameters':{'type':'object','properties':{'name':{'type':'string'}},'required':['name']}}}
        with patch('agents.Runner.run', new=AsyncMock(return_value=result)) as runner:
            value = await openai_agent.next_message([{'role':'system','content':'Sir'}, {'role':'user','content':'Open notepad'}],
                                                   [schema], {'key':'test','base':'https://api.openai.com/v1','chat':'gpt-5.4'})
            self.assertEqual(value['tool_calls'][0]['function']['name'], 'open_app')
            agent = runner.call_args.args[0]
            self.assertEqual(agent.tool_use_behavior, 'stop_on_first_tool')
            self.assertTrue(runner.call_args.kwargs['run_config'].tracing_disabled)
            self.assertEqual(len(agent.mcp_servers), 1)

    async def test_sdk_final_answer(self):
        result = SimpleNamespace(raw_responses=[], final_output='Hallo, Sir.')
        with patch('agents.Runner.run', new=AsyncMock(return_value=result)):
            value = await openai_agent.next_message([{'role':'system','content':'Sir'}], [],
                                                   {'key':'test','base':'https://api.openai.com/v1','chat':'gpt-5.4'})
            self.assertEqual(value['content'], 'Hallo, Sir.')
            self.assertEqual(value['tool_calls'], [])

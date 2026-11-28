import os
import unittest
from unittest.mock import AsyncMock, patch
from types import SimpleNamespace
import openai_agent


class SavedAgentTests(unittest.IsolatedAsyncioTestCase):
    async def test_saved_definition_loaded_and_cached(self):
        agent = SimpleNamespace(name='JARVIS', instructions='Sir', model='gpt-5.4')
        retrieve = AsyncMock(return_value=agent)
        client = SimpleNamespace(beta=SimpleNamespace(agents=SimpleNamespace(retrieve=retrieve)))
        with patch.dict(os.environ, {'JARVIS_OPENAI_AGENT_ID':'agent-test'}), patch.object(openai_agent, '_definitions', {}):
            self.assertIs(await openai_agent.saved_definition(client), agent)
            self.assertIs(await openai_agent.saved_definition(client), agent)
            retrieve.assert_awaited_once_with('agent-test')

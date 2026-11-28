import unittest
from unittest.mock import patch,AsyncMock
import httpx
from starlette.testclient import TestClient
from public_gateway import PublicGateway


class PublicTests(unittest.TestCase):
    def gateway(self):
        with patch('public_gateway.config',return_value={'JARVIS_PUBLIC_TOKEN':'x'*40,'JARVIS_TOKEN':'internal'}):
            return PublicGateway()

    def test_private_routes_and_auth(self):
        gateway=self.gateway();client=TestClient(gateway)
        self.assertEqual(client.get('/api/local-session').status_code,403)
        self.assertEqual(client.get('/api/laptop/poll').status_code,404)
        self.assertEqual(client.get('/api/status').status_code,401)

    def test_public_key_converted_only_on_server(self):
        gateway=self.gateway()
        with patch.object(gateway.client,'request',new=AsyncMock(return_value=httpx.Response(200,json={'ok':True}))) as call:
            result=TestClient(gateway).get('/api/status',headers={'Authorization':'Bearer '+'x'*40})
            self.assertEqual(result.status_code,200)
            self.assertEqual(call.call_args.kwargs['headers']['Authorization'],'Bearer internal')

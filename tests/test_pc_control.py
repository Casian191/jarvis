import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock
from starlette.testclient import TestClient
import main
import pc_tools
import desktop_tools


class PCTests(unittest.TestCase):
    def test_edit_backup_and_syntax(self):
        with tempfile.TemporaryDirectory() as folder, patch('pc_tools.WORKSPACE',Path(folder)):
            pc_tools.write_file('hello.py','print("Hallo")\n')
            self.assertTrue(pc_tools.check_python('hello.py')['valid'])
            result=pc_tools.edit_file('hello.py','Hallo','Sir')
            self.assertEqual((Path(folder)/result['backup']).read_text(),'print("Hallo")\n')
            pc_tools.edit_file('hello.py','print("Sir")','print(')
            self.assertFalse(pc_tools.check_python('hello.py')['valid'])
            with self.assertRaises(ValueError):
                pc_tools.edit_file('hello.py','absent','new')

    def test_confirmation_prevents_typing(self):
        with self.assertRaises(main.ConfirmationRequired):
            main.execute('pc_type_text',{'text':'Hallo'},'Schreibe Hallo')

    def test_voice_confirmation(self):
        main.rate.clear()
        main.pending_actions['pc-test']={'tool':'pc_type_text','args':{'text':'Hallo'},'user':'Schreibe Hallo','created':main.time.monotonic()}
        with patch.dict(main.TOOLS['pc_type_text'], {'handler':MagicMock(return_value={'status':'dispatched'})}):
            response=TestClient(main.app).post('/api/chat',headers={'Authorization':'Bearer '+main.TOKEN},json={'text':'ja','session':'pc-test'})
            self.assertEqual(response.status_code,200)
            main.TOOLS['pc_type_text']['handler'].assert_called_once_with(text='Hallo')
        main.sessions.pop('pc-test',None)

    def test_coordinates_validated(self):
        fake=MagicMock()
        fake.size.return_value=(100,100)
        with patch('desktop_tools.gui',return_value=fake):
            with self.assertRaises(ValueError):
                desktop_tools.click('200','10')
            fake.click.assert_not_called()

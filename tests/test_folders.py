import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import main
import pc_tools


class FolderToolTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name).resolve()
        self.env = patch.dict(os.environ, {'JARVIS_ALLOWED_DIRS': str(self.root)})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.folder.cleanup()

    def test_create_folder_with_subfolders(self):
        result = pc_tools.create_folder(str(self.root / 'Projekte' / 'Minecraft'))
        self.assertEqual(result['status'], 'created')
        self.assertTrue((self.root / 'Projekte' / 'Minecraft').is_dir())
        self.assertEqual(pc_tools.create_folder(str(self.root / 'Projekte'))['status'], 'exists')

    def test_create_folder_outside_is_blocked(self):
        with self.assertRaises(ValueError):
            pc_tools.create_folder(str(self.root.parent / 'fremd'))
        with self.assertRaises(ValueError):
            pc_tools.create_folder(str(self.root / '.versteckt'))

    def test_move_and_rename_without_overwrite(self):
        (self.root / 'a.txt').write_text('x', encoding='utf-8')
        (self.root / 'Ziel').mkdir()
        self.assertEqual(pc_tools.move_path(str(self.root / 'a.txt'), str(self.root / 'b.txt'))['status'], 'moved')
        pc_tools.move_path(str(self.root / 'b.txt'), str(self.root / 'Ziel'))
        self.assertTrue((self.root / 'Ziel' / 'b.txt').exists())
        (self.root / 'b.txt').write_text('neu', encoding='utf-8')
        with self.assertRaises(ValueError):
            pc_tools.move_path(str(self.root / 'b.txt'), str(self.root / 'Ziel'))
        with self.assertRaises(ValueError):
            pc_tools.move_path(str(self.root), str(self.root / 'Ziel'))
        with self.assertRaises(ValueError):
            pc_tools.move_path(str(self.root / 'Ziel'), str(self.root / 'Ziel' / 'innen'))

    def test_move_needs_confirmation_create_does_not(self):
        with self.assertRaises(main.ConfirmationRequired):
            main.execute('move_path', {'source': str(self.root / 'x'), 'destination': str(self.root / 'y')}, 'verschieben')
        result = main.execute('create_folder', {'path': str(self.root / 'Neu')}, 'Ordner erstellen')
        self.assertEqual(result['status'], 'created')

    def test_credential_files_are_blocked(self):
        for name in ('Migration.json', 'credentials.json', 'id_ed25519'):
            (self.root / name).write_text('geheim', encoding='utf-8')
            with self.assertRaises(ValueError):
                pc_tools.read_file(str(self.root / name))

    def test_tools_run_on_pc_agent(self):
        self.assertIn('create_folder', main.remote_pc.PC_TOOLS)
        self.assertIn('move_path', main.remote_pc.PC_TOOLS)


if __name__ == '__main__':
    unittest.main()

"""Exercise asset retention against a disposable local Git remote."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

PUBLISH = Path(__file__).parents[1] / 'tools/hardware/publish.py'

class PublishTests(unittest.TestCase):
    def test_rebuild_keeps_old_paths_and_next_snapshots_stay_bounded(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); remote=root/'remote.git'; project=root/'project'; output=root/'output'
            subprocess.run(['git','init','--bare',str(remote)],check=True,capture_output=True)
            subprocess.run(['git','init',str(project)],check=True,capture_output=True)
            subprocess.run(['git','-C',str(project),'remote','add','origin',str(remote)],check=True)
            (project/'source.txt').write_text('Uncommitted source work')
            output.mkdir()
            def publish(snapshot, filename):
                for file in output.iterdir():file.unlink()
                (output/'project.json').write_text(json.dumps({'snapshot':snapshot}))
                (output/filename).write_text('model')
                subprocess.run([sys.executable,str(PUBLISH),str(project),str(output)],check=True,capture_output=True)
                return subprocess.check_output(['git','--git-dir',str(remote),'ls-tree','-r','--name-only','project-assets'],text=True).splitlines()
            first='a'*40;second='b'*40;third='c'*40
            publish(first,'board.glb')
            paths=publish(first,'board-view.glb')
            self.assertIn(first+'/board.glb',paths)
            self.assertIn(first+'/board-view.glb',paths)
            paths=publish(second,'board-view.glb')
            self.assertIn(first+'/board.glb',paths)
            paths=publish(third,'board-view.glb')
            self.assertFalse(any(path.startswith(first+'/') for path in paths))
            self.assertIn(second+'/board-view.glb',paths)
            self.assertIn(third+'/board-view.glb',paths)
            self.assertEqual((project/'source.txt').read_text(),'Uncommitted source work')
            self.assertEqual(subprocess.check_output(['git','-C',str(project),'status','--porcelain'],text=True),'?? source.txt\n')

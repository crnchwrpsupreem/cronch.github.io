import importlib.util
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).parents[1]/'tools/hardware'))
spec=importlib.util.spec_from_file_location('hardware_export',Path(__file__).parents[1]/'tools/hardware/export.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)

class ModelPathsTests(unittest.TestCase):
    def test_legacy_library_reference_resolves_to_available_step(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);library=root/'models';library.mkdir()
            step=library/'DIP-16.step';step.write_text('model')
            board=root/'board.kicad_pcb';board.write_text('(model "${KICAD8_3DMODEL_DIR}/DIP-16.wrl" (scale (xyz 1 1 1)))')
            with patch.dict(os.environ,{'KICAD10_3DMODEL_DIR':str(library)}):module.prepare_models(board,root)
            self.assertIn(str(step),board.read_text())
            self.assertNotIn('${',board.read_text())
            self.assertIn('(scale (xyz 1 1 1))',board.read_text())

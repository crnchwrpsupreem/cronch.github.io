import importlib.util
import json
from pathlib import Path
import struct
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('web_model', Path(__file__).parents[1] / 'tools/hardware/web_model.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class WebModelTests(unittest.TestCase):
    def test_board_opacity_preserves_components_and_geometry(self):
        model = {'scene':0, 'scenes':[{'nodes':[0]}],
                 'nodes':[{'children':[1,2]}, {'mesh':0}, {'children':[3]}, {'mesh':1}],
                 'meshes':[{'primitives':[{'material':0}]}, {'primitives':[{'material':1}]}],
                 'materials':[{'alphaMode':'BLEND','pbrMetallicRoughness':{'baseColorFactor':[0.1,0.2,0.3,0.83]}},
                              {'alphaMode':'BLEND','pbrMetallicRoughness':{'baseColorFactor':[1,1,1,0.5]}}]}
        payload=json.dumps(model).encode(); payload+=b' '*(-len(payload)%4)
        geometry=b'\x01\x02\x03\x04'
        body=struct.pack('<II',len(payload),0x4E4F534A)+payload+struct.pack('<II',4,0x004E4942)+geometry
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'test.glb';path.write_bytes(struct.pack('<4sII',b'glTF',2,12+len(body))+body)
            self.assertEqual(module.opaque_board_surfaces(path),1)
            result=path.read_bytes();size=struct.unpack_from('<I',result,12)[0];updated=json.loads(result[20:20+size])
            self.assertEqual(updated['materials'][0]['alphaMode'],'OPAQUE')
            self.assertEqual(updated['materials'][0]['pbrMetallicRoughness']['baseColorFactor'][3],1)
            self.assertEqual(updated['materials'][1],model['materials'][1])
            self.assertEqual(updated['meshes'],model['meshes'])
            self.assertEqual(result[20+size:],struct.pack('<II',4,0x004E4942)+geometry)
            self.assertEqual(struct.unpack_from('<I',result,8)[0],len(result))
            self.assertEqual(module.opaque_board_surfaces(path),0)

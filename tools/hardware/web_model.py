"""Make KiCad board surfaces opaque to avoid glTF transparency sorting artifacts."""
import json
import struct


def opaque_board_surfaces(path):
    data = path.read_bytes()
    magic, version, length = struct.unpack_from('<4sII', data)
    if magic != b'glTF' or version != 2 or length != len(data):
        raise ValueError('Invalid GLB header')
    chunks = []
    offset = 12
    while offset < len(data):
        size, kind = struct.unpack_from('<II', data, offset)
        payload = data[offset + 8:offset + 8 + size]
        if len(payload) != size:
            raise ValueError('Truncated GLB chunk')
        chunks.append((kind, payload))
        offset += 8 + size
    if not chunks or chunks[0][0] != 0x4E4F534A:
        raise ValueError('Missing GLB JSON chunk')
    model = json.loads(chunks[0][1])
    # KiCad puts board layers directly under its assembly root. Components have
    # their own placement nodes, so their transparent materials remain intact.
    scene = model['scenes'][model.get('scene', 0)]
    board_materials = set()
    for root in scene['nodes']:
        for child in model['nodes'][root].get('children', []):
            node = model['nodes'][child]
            if 'mesh' in node:
                for primitive in model['meshes'][node['mesh']]['primitives']:
                    if 'material' in primitive:
                        board_materials.add(primitive['material'])
    changed = 0
    for index in board_materials:
        material = model['materials'][index]
        if material.get('alphaMode') == 'BLEND':
            material['alphaMode'] = 'OPAQUE'
            factor = material.get('pbrMetallicRoughness', {}).get('baseColorFactor')
            if factor is not None:
                factor[3] = 1.0
            changed += 1
    payload = json.dumps(model, separators=(',', ':')).encode()
    payload += b' ' * (-len(payload) % 4)
    chunks[0] = (chunks[0][0], payload)
    body = b''.join(struct.pack('<II', len(payload), kind) + payload for kind, payload in chunks)
    path.write_bytes(struct.pack('<4sII', b'glTF', 2, len(body) + 12) + body)
    print(f'Made {changed} board surface materials opaque for browser rendering')
    return changed

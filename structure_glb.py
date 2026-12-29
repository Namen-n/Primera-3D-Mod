# SPDX-License-Identifier: AGPL-3.0-only
"""Export the same textured quads as the native renderer, in an editable GLB."""
import io
import json
import math
import struct

from structure_meshes import FACE


def glb(mesh, name):
    binary, views, accessors = bytearray(), [], []

    def append(data, target=None):
        view = {'buffer':0, 'byteOffset':len(binary), 'byteLength':len(data)}
        if target:
            view['target'] = target
        views.append(view)
        binary.extend(data)
        binary.extend(bytes(-len(binary) % 4))
        return len(views)-1

    def accessor(items, n, typ='f'):
        payload = b''.join(struct.pack('<'+typ*n, *item) for item in items)
        record = {'bufferView': append(payload, 34963 if n==1 else 34962),
                  'componentType': 5126 if typ=='f' else 5123, 'count':len(items),
                  'type':'SCALAR' if n==1 else f'VEC{n}'}
        if not accessors:
            record.update(min=list(map(min,zip(*items))), max=list(map(max,zip(*items))))
        accessors.append(record)
        return len(accessors)-1

    vertices, normals, colors, uv, indices = [], [], [], [], []
    blend = False
    for face in mesh.faces:
        values = FACE.unpack(face)
        # glTF is Y-up. Front is +Z. Export one tile as one unit.
        points = [(values[i]/2048,values[i+2]/2048,values[i+1]/2048) for i in range(0,12,3)]
        shade, alpha = values[16:]
        blend |= alpha < 255
        start = len(vertices)
        vertices.extend(points)
        v = [p-q for p,q in zip(points[3],points[0])]
        w = [p-q for p,q in zip(points[1],points[0])]
        normal = [v[i-2]*w[i-1]-v[i-1]*w[i-2] for i in range(3)]
        length = math.sqrt(sum(x*x for x in normal))
        if not length:
            raise ValueError(f'Degenerate face in {name}')
        normals.extend([tuple(x/length for x in normal)]*4)
        x,y,u,v = [k/65535 for k in values[12:16]]
        uv.extend(((x,y),(u,y),(u,v),(x,v)))
        colors.extend([((shade/255)**2.2,)*3 + (alpha/255,)]*4)
        indices.extend((start+i,) for i in (0,2,1,0,3,2))
    attributes = {'POSITION':accessor(vertices,3), 'NORMAL':accessor(normals,3),
                  'TEXCOORD_0':accessor(uv,2), 'COLOR_0':accessor(colors,4)}
    primitive = {'attributes':attributes,'indices':accessor(indices,1,'H'),'material':0}
    png = io.BytesIO()
    mesh.image.save(png,'PNG')
    png_view = append(png.getvalue())
    material = {'doubleSided':True, 'alphaMode':'BLEND' if blend else 'MASK',
                'pbrMetallicRoughness':{'baseColorTexture':{'index':0},
                                        'metallicFactor':0,'roughnessFactor':.87}}
    if not blend:
        material['alphaCutoff'] = 9/255
    doc = {'asset':{'version':'2.0','generator':'Primera structure library'},
           'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0,'name':name}],
           'meshes':[{'primitives':[primitive]}],'materials':[material],
           'textures':[{'source':0,'sampler':0}],
           'samplers':[{'magFilter':9728,'minFilter':9728,'wrapS':33071,'wrapT':33071}],
           'images':[{'bufferView':png_view,'mimeType':'image/png'}],
           'accessors':accessors,'bufferViews':views,'buffers':[{'byteLength':len(binary)}]}
    header = json.dumps(doc,separators=(',',':')).encode()
    header += b' ' * (-len(header) % 4)
    return (struct.pack('<4sIII4s', b'glTF',2,28+len(header)+len(binary),len(header),b'JSON') +
            header + struct.pack('<I4s',len(binary),b'BIN\0') + binary)

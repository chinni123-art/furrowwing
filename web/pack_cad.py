"""Optional CAD to browser mesh conversion. See README for the OpenSCAD export."""
from pathlib import Path
import gzip
import struct
import sys
import numpy as np

TONES = ['shell','coal','graphite','orange','alloy','glass','iris','lamp']
PARTS = ['frame','thermal','rgb','multispectral','relay']


def pack(folder):
    # Binary STL. Quantize mm into int16 units of 0.02 mm, with one material ID per triangle.
    out = bytearray()
    for group in PARTS:
        blocks = []
        for i, name in enumerate(TONES):
            stl = folder / f'{group}_{name}.stl'
            if not stl.exists():
                continue
            raw = stl.read_bytes()
            n, = struct.unpack_from('<I', raw, 80)
            assert len(raw)==84+50*n, stl
            xyz = np.ndarray((n,9),dtype='<f4',buffer=raw,offset=96,strides=(50,4))
            assert np.isfinite(xyz).all() and abs(xyz).max() < 655
            facets = np.empty((n,10),dtype='<i2')
            facets[:,:9] = np.rint(xyz*50).astype('<i2')
            facets[:,9] = i
            blocks.append(facets)
        if len(blocks) < 5:
            raise ValueError(f'Missing geometry for {group}')
        faces=np.vstack(blocks)
        print(group, len(faces), 'triangles')
        out.extend(struct.pack('<I',len(faces)))
        out.extend(faces.tobytes())
    dest = Path(__file__).resolve().parent / 'assets' / 'model.gz'
    dest.write_bytes(gzip.compress(out, compresslevel=9,mtime=0))


if __name__ == '__main__':
    pack(Path(sys.argv[1]))

"""data/Cover_R6.npz: python build/build_cover.py          needs SciPy"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(HERE), str(HERE.parent/'08_R4_Tissue')]; sys.dont_write_bytecode = True
from soft import cover                                                                      # noqa: E402
from tissue.layer import load                                                               # noqa: E402

m = load(); v = np.asarray(m.deform({}, {'model_figure': 1.})[0], float); d = cover.distances(v); a, b, t, q, piece, gap = cover.cut(v, np.asarray(m.tri), d)
p = v[a]*(1-t[:, None])+v[b]*t[:, None]; np.savez_compressed(cover.DATA/'Cover_R6.npz', a=a.astype(np.uint16), b=b.astype(np.uint16), t=t.astype(np.float32), tri=q.astype(np.uint16), piece=piece.astype(np.uint8), gap=gap.astype(np.float32), under=cover.under(d).astype(np.float32), bridge=cover.between(p).astype(np.float32), span=cover.spans(p).astype(np.float32)); print('COVER points', len(a), 'triangles', len(q), 'top', int((piece == 0).sum()))

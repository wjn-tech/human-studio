"""Find faces that tear when she walks, runs, sits and jumps: thin bridges between bits that only touched in the original. Writes data/<outfit>.npz again without them.
    python build/stress.py WORK_FOLDER [outfit ...]"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(HERE), sys.argv[1]]; names = sys.argv[2:]; sys.argv = sys.argv[:1]
from simu import MOVE, V, MO, loop, setup          # the small test bench of the work folder

for n in names or ('knit', 'casual', 'coat', 'qipao_armor', 'qipao_flower', 'rogue'):
    q, C, at, _ = setup(n, 'model'); t = q.tri.astype(int); e = [(0, 1), (1, 2), (2, 0)]; x0 = q.z['at'].astype(float); v0 = q.on_nodes(x0); L = np.stack([np.linalg.norm(v0[t[:, a]]-v0[t[:, b]], axis=1) for a, b in e], 1); bad = np.zeros(len(t), int); k = 0
    for m in ('Walk', 'Run', 'Jump'):
        how, count = MOVE[m]
        for x in loop(C, at, how, count, warm=20)[::4]:
            v = q.on_nodes(x); l = np.stack([np.linalg.norm(v[t[:, a]]-v[t[:, b]], axis=1) for a, b in e], 1); bad += ((l > 2.6*L+.012) | (l > L+.045)).any(1); k += 1
    drop = (bad > max(1, .06*k)) & (v0[t].mean(1)[:, 2] < .95);          # above, cloth between arm and body really is pulled
    A = np.linalg.norm(np.cross(v0[t[:, 1]]-v0[t[:, 0]], v0[t[:, 2]]-v0[t[:, 0]]), axis=1)/2; print('Q', n, 'pictures', k, 'torn at least once', int((bad > 0).sum()), 'taken away', int(drop.sum()), 'of', len(t), 'area %.2f %%' % (100*A[drop].sum()/A.sum()))
    z = dict(q.z); z['tri'] = q.tri[~drop]; z['uv'] = q.uv[~drop]; np.savez_compressed(HERE/f'data/{n}.npz', **z)

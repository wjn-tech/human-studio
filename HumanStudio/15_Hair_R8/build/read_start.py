"""Skin of the start figure as points with directions, for hair at rest: data/start.npz.   python build/read_start.py  (bpy 4.3)"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(HERE/'review'))
import numpy as np                                                                          # noqa: E402


def write(j):
    """j: hair.blend.Work of the start figure without clothes, standing."""
    j.keep = None; M, p, n, _ = j.frame(len(j.poses)-1); np.savez_compressed(HERE/'data/start.npz', p=p.astype(np.float32), n=n.astype(np.float16)); print('START', len(p), np.abs(M-__import__('hair.data', fromlist=['roots']).roots()['bone'][:3]).max())


if __name__ == '__main__':
    from hair_bench import H, K, X, C, B, V, pose, s, hair                                             # noqa: E402
    H.still = lambda *a: None; pose('Standing'); hair('waves'); P, w, loop = K.way(s, B, X, V, C, ''); write(H.Work(s, B.rig(), X.fitted(s, K.soft_choice(s)), P, w, loop))

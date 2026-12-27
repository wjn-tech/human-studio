"""A movement as a loop, and the same movement as a few shapes for a game engine. NumPy only."""
import numpy as np

from rig import motion
from rig.core import key_weights

from . import moves


def pictures(S, R, how, count, out, warm=1.4):
    """Works out one picture after the other and gives back how much is done. S: fitted solver, R: rig with the joints of this figure in R.now, how: function 0..1 -> pose. out: list for the states."""
    w = int(warm*30)
    for i in range(-w, count+1):
        ang, root = motion.solve(R, R.now, how((i % count)/count)); M = R.pose(R.now, ang, root); S.flex(moves.work(R, R.now, R.local) if S.tension else {}); g, t = S.targets(M, key_weights(R, R.now, R.local))
        if i == -w:
            S.start(g, t)
        d = S.step(g, t)
        if i >= 0:
            out.append((d.copy(), M))
        yield (i+w+1)/(w+count+1)


def closed(D):
    """count + 1 states -> count states whose end fits the beginning."""
    n = len(D)-1; miss = D[n]-D[0]; return [d-miss*(i/n) for i, d in enumerate(D[:n])]


def loop(S, R, how, count, warm=1.4):
    out = []
    for _ in pictures(S, R, how, count, out, warm):
        pass
    return closed([d for d, _ in out]), [M for _, M in out[:count]]


def shapes(S, R, D, matrices, most=20, error=.0004):
    """Movement of the skin -> (shapes in the T-pose, weights per picture, largest rest in metres). Engines add shapes before the skeleton, so the movement is turned back into the T-pose first."""
    U = []
    for d, M in zip(D, matrices):
        T = np.einsum('vk,vkij->vij', R.weight, M[R.bone])[:, :, :3]; U.append(np.linalg.solve(T, S.spread(d)[:, :, None])[:, :, 0])
    U = np.array(U); on = np.flatnonzero(np.abs(U).max((0, 2)) > 2e-5); A = U[:, on].reshape(len(U), -1); mean = A.mean(0); B = A-mean; G = B@B.T; e, V = np.linalg.eigh(G); k = np.argsort(-e)[:most-1]; best = None
    for n in range(1, len(k)+1):
        W = V[:, k[:n]]; P = W.T@B; rest = np.linalg.norm((B-W@P).reshape(len(U), -1, 3), axis=2).max(); best = (W, P, rest)
        if rest < error:
            break
    W, P, rest = best; s = np.abs(W).max(0); full = np.zeros((len(P)+1, U.shape[1], 3)); full[0, on] = mean.reshape(-1, 3); full[1:, on] = (P*s[:, None]).reshape(len(P), -1, 3); return full, np.c_[np.ones(len(U)), W/s], float(rest)

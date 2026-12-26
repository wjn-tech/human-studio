"""Optional repair of small faults in the upper neck of the default body: very narrow triangles below the rim stand at angles of up to 60
degrees to their neighbours, which shows as two dents and some fine scratches in hard side light. The points of the upper neck move along
the skin normal, by about a millimetre at most, to where the skin bends least (quadratic bending energy over all edges), held near
their old place. The rim itself never moves. NumPy only. Off until the owner decides, the default body stays as it is."""
import numpy as np


def repair(v, tri, rim, low=1.440, ease=.012, hold=2e9):
    no = np.zeros(len(v), bool); no[rim] = True; near = (v[:, 2] > low-.03) & (np.hypot(v[:, 0], v[:, 1]-.02) < .10); t = tri[near[tri].all(1)]; ids = np.unique(t); loc = {i: k for k, i in enumerate(ids.tolist())}
    f = np.cross(v[t[:, 1]]-v[t[:, 0]], v[t[:, 2]]-v[t[:, 0]]); n = np.zeros((len(v), 3)); area = np.zeros(len(v)); E = {}
    for k in range(3):
        np.add.at(n, t[:, k], f); np.add.at(area, t[:, k], np.linalg.norm(f, axis=1)/6)
    m = np.array([(np.exp(-.5*(np.linalg.norm(v[ids]-v[i], axis=1)/.006)**2)[:, None]*n[ids]).sum(0) for i in ids]); m /= np.linalg.norm(m, axis=1, keepdims=True)
    for q in t.tolist():
        for i in range(3):
            E.setdefault((min(q[i], q[i-1]), max(q[i], q[i-1])), []).append(q[i-2])
    cot = lambda a, b: a@b/max(np.linalg.norm(np.cross(a, b)), 1e-12); free = np.flatnonzero((v[ids, 2] > low) & ~no[ids]); is_free = np.zeros(len(ids), bool); is_free[free] = True; rows = []
    for (a, b), o in E.items():
        if len(o) != 2 or not any(is_free[loc[x]] for x in (a, b, *o)):
            continue
        x0, x1, x2, x3 = v[a], v[b], v[o[0]], v[o[1]]; c1, c2, c3, c4 = cot(x1-x0, x2-x0), cot(x1-x0, x3-x0), cot(x0-x1, x2-x1), cot(x0-x1, x3-x1); r = np.zeros(len(ids)); r[loc[a]] += c3+c4; r[loc[b]] += c1+c2; r[loc[o[0]]] -= c1+c3; r[loc[o[1]]] -= c2+c4
        rows.append(r*np.sqrt(6/(np.linalg.norm(np.cross(x1-x0, x2-x0))+np.linalg.norm(np.cross(x1-x0, x3-x0)))))
    K = np.array(rows); G = np.zeros((len(free),)*2); y = np.zeros(len(free)); s = np.clip((v[ids[free], 2]-low)/ease, .02, 1.)
    for a in range(3):
        M = K[:, free]*m[free, a]; G += M.T@M; y -= M.T@(K@v[ids, a])
    x = np.linalg.solve(G+np.diag(hold*area[ids[free]]/s**4), y); i = ids[free]; d = x[:, None]*m[free]; k = np.linalg.norm(d, axis=1) > 2e-6; return i[k], d[k]

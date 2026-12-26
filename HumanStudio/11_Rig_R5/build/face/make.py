"""Make the data of the moving face again, step by step:
    python build/face/make.py ICT_FACEKIT/FaceXModel WORK_FOLDER OUT_FOLDER       (Python with bpy, NumPy, SciPy, OpenCV; gcc). About 15 minutes
ICT FaceKit (github.com/ICT-VGL/ICT-FaceKit, MIT licence) is not part of this project and must be downloaded first.

ict.py         read the scan data                         extract.py     read the R9 head, 4 refined faces, 12 characters
lm_run.py      find lid edges and lip edges on both       reg.py         lay the scanned head over the mean of the four faces
fit.py         carry each movement over (dt.py), jaw and teeth, fill the mouth, both sides alike
lids_build.py  partners of the lid edges                  bite.py        distance of the teeth
shapes.py      ARKit names, tongue, limits                pack.py        data/Face_Shapes_R5.npz, Face_Lids_R5.npz
lines.py       data/Face_Lines_R5.png"""
import os,shutil,subprocess,sys
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent;ict,work,out=(Path(x).resolve() for x in sys.argv[1:4]);work.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
E={**os.environ,'HS_ROOT':str(H.parents[2]),'HS_ICT':str(ict),'HS_OUT':str(out),'PYTHONPATH':str(H),'PYTHONDONTWRITEBYTECODE':'1'}
subprocess.run(['gcc','-O3','-march=native','-ffast-math','-shared','-fPIC','-o',str(work/'libras.so'),str(H/'ras.c'),'-lm'],check=True)
for s in ('ict','extract','lm_run','reg','fit','lids_build','bite','shapes','pack'):
    print('----',s,flush=True);subprocess.run([sys.executable,str(H/f'{s}.py')],cwd=work,env=E,check=True)
z=dict(np.load(work/'lines_uv.npz',allow_pickle=True));np.savez(work/'lines_in.npz',v=np.load(work/'reg.npz')['R0'],**z);subprocess.run([sys.executable,str(H/'lines.py'),str(work/'lines_in.npz'),str(out/'Face_Lines_R5.png')],check=True)

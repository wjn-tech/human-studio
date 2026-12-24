from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import sys,json
P=Path('r2');O=P/'out';A=O/'High_Resolution_Views';N=O/'Final_Review_Views'
def pack(name,files):
 r=O/name
 with ZipFile(r,'w',ZIP_DEFLATED,compresslevel=5) as z:
  for f,arc in files: z.write(f,arc)
 with ZipFile(r) as z:assert z.testzip() is None;print(r,len(z.namelist()),r.stat().st_size)
if 'views' in sys.argv:
 prior=[q for q in A.glob('*.png') if q.name.startswith(('F01','Source'))];new=list(N.glob('*.png'))
 assert len(prior)==18 and len(new)==20,(len(prior),len(new))
 comps=[O/f for f in ('Body_Art_Comparison.png','Neck_Art_Comparison.png','Gray_Training_Suit_Review.jpg')]
 pack('Human_Studio_P20R2_High_Resolution_Views.zip',[(x,'High_Resolution_Views/'+x.name) for x in sorted([*prior,*new])]+[(x,x.name) for x in comps])
else:
 f=[*O.glob('*.blend'),*O.glob('*.json'),*O.glob('*.md')]
 scripts=[*sorted((P/'src').glob('*.py')),Path('f01/geom.py')]
 assert len(list(O.glob('*.blend')))==3 and len(list(O.glob('*.json')))==3
 pack('Human_Studio_P20R2_ArtMaster_INTERNAL.zip',[(q,'r2/out/'+q.name) for q in f]+[(q,q.as_posix()) for q in scripts])

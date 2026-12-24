"""Publish signed height and a conservative independent projection gate."""
from pathlib import Path
import json,sys
import numpy as np
from scipy.ndimage import distance_transform_edt
from PIL import Image
R=Path(__file__).resolve().parent;n=int(sys.argv[-1])
def smooth(v,a,b):
 t=np.clip((v-a)/(b-a),0.,1.);return t*t*(3-2*t)
manifest={}
for tile in range(1001,1012):
 data=np.load(R/f'_ray_fields_{n}.{tile}.npz')
 raw=data['distance'];eligible=(data['face']>=0)&(~data['overlap'].astype(bool));hit=np.isfinite(raw)
 magnitude=np.where(hit,abs(raw),1.)
 safe=hit&(magnitude<=.002)&eligible
 # Attenuate 1.0–2.0 mm offsets; any longer accepted rays remain diagnostic
 # only. Fade near missing rays and UV-island edges; don't exaggerate
 # cross-island instability or the open seam at material handoff.
 clearance=distance_transform_edt(safe)
 confidence=np.where(safe,smooth(clearance,.9,4.4)*(1-smooth(magnitude,.001,.002)),0.)
 # Neutral gray fills untrustworthy samples; signed scale in metres is retained.
 signed=np.where(safe,raw,0.)
 gray=np.round(np.clip(.5+signed/.004,0.,1.)*65535).astype('<u2')
 Image.fromarray(np.ascontiguousarray(gray[::-1])).save(R/f'Body_Displacement_Signed_MM.{tile}.png')
 gate=np.rint(np.clip(confidence,0.,1.)*255).astype(np.uint8)
 Image.fromarray(np.ascontiguousarray(gate[::-1])).save(R/f'Body_BakeConfidence.{tile}.png')
 manifest[str(tile)]={'atlas_texels':int(eligible.sum()),'accepted_bidirectional_rays':int(hit.sum()),
  'signed_output_texels':int(safe.sum()),'discarded_abs_over_2mm':int((hit&(~safe)).sum()),
  'usable_confidence_nonzero_texels':int(np.count_nonzero(gate)),
  'confidence_at_least_half':int((gate>=128).sum())}
(R/'Body_BakeConfidence_Manifest.json').write_text(json.dumps({'settings':{'resolution':n,'declared_signed_scale_m':.004,'signed_midlevel':.5,'threshold_abs_m':.002,'uv':'Body_UV_v14','png_orientation':'UDIM raster Y flipped to top-row-first PNG'},'tiles':manifest},indent=2))
print(manifest)

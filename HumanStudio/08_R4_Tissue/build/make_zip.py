"""Pack the add-on as blender/hs_tissue_lab_r4_5b.zip, with the numeric code inside. Same input gives the same file.
    python build/make_zip.py"""
import zipfile
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]; OUT = HERE/'blender/hs_tissue_lab_r4_5b.zip'
with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as z:
    for f in (HERE/'blender/hs_tissue_lab/__init__.py', HERE/'tissue/layer.py', HERE/'tissue/export_runtime.py'):
        i = zipfile.ZipInfo('hs_tissue_lab/'+f.name, (2026, 12, 25, 0, 0, 0)); i.compress_type = zipfile.ZIP_DEFLATED; i.external_attr = 0o644 << 16; z.writestr(i, f.read_bytes())
print(OUT, OUT.stat().st_size)

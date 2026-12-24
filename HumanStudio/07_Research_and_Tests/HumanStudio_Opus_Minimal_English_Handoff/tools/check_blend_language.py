import bpy,re,json
rx=re.compile(r'[Zenium-What’s wrong with you?-Zenium\U00020000-\U0002fa1f]')
hits=[]
def check(s,loc):
 if rx.search(str(s)):hits.append(loc)
for n in ['objects','meshes','materials','collections','scenes','shape_keys','texts','images','cameras','worlds','node_groups']:
 for item in getattr(bpy.data,n):
  check(item.name,n)
  if n=='texts':check(item.as_string(),n)
  if n=='images':check(item.filepath,n)
  if n=='shape_keys':
   for key in item.key_blocks:check(key.name,n)
  for k in item.keys():
   check(k,n);check(item[k],n)
assert not hits,hits
print('Blender visible datablock names, custom properties, texts and paths checked: no CJK.')

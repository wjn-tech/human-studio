"""Create a compact geometry-only GLB. Original positions and triangle indices remain byte-identical. Normals, UVs and textures are omitted, not edited."""
import sys,struct,json,hashlib,pathlib
source=pathlib.Path(sys.argv[1]);target=pathlib.Path(sys.argv[2]);data=source.read_bytes()
magic,version,length=struct.unpack_from('<4sII',data,0);assert magic==b'glTF' and version==2
n,typ=struct.unpack_from('<II',data,12);assert typ==0x4E4F534A
doc=json.loads(data[20:20+n]);offs=20+n;n2,typ2=struct.unpack_from('<II',data,offs);assert typ2==0x004E4942
binary=data[offs+8:offs+8+n2]
assert len(doc['meshes'])==1 and len(doc['meshes'][0]['primitives'])==1
primitive=doc['meshes'][0]['primitives'][0]
indices=doc['accessors'][primitive['indices']].copy();positions=doc['accessors'][primitive['attributes']['POSITION']].copy()
accessors=[indices,positions];oldviews=doc['bufferViews'];newbuf=bytearray();newviews=[];hashes={}
for name,a in zip(['triangle_indices','positions'],accessors):
 assert 'sparse' not in a
 v=oldviews[a['bufferView']].copy();start=v.get('byteOffset',0);blob=binary[start:start+v['byteLength']]
 hashes[name]=hashlib.sha256(blob).hexdigest()
 while len(newbuf)%4:newbuf.append(0)
 v['byteOffset']=len(newbuf);a['bufferView']=len(newviews);newviews.append(v);newbuf.extend(blob)
primitive['attributes']={'POSITION':1};primitive['indices']=0;primitive.pop('material',None)
doc['accessors']=accessors;doc['bufferViews']=newviews
for k in ('images','textures','materials','samplers','extensions','extensionsUsed','extensionsRequired'):doc.pop(k,None)
doc['asset']={'version':'2.0','generator':'Human Studio compact source target; exact positions and triangles'}
doc['buffers']=[{'byteLength':len(newbuf)}]
j=json.dumps(doc,separators=(',',':'),ensure_ascii=True).encode();j+=b' '*((-len(j))%4);newbuf+=b'\0'*((-len(newbuf))%4)
res=struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(newbuf))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(newbuf),0x004E4942)+newbuf
target.write_bytes(res)
for name,v in zip(hashes,newviews):
 blob=newbuf[v['byteOffset']:v['byteOffset']+v['byteLength']];assert hashlib.sha256(blob).hexdigest()==hashes[name]
print(json.dumps({'original_sha256':hashlib.sha256(data).hexdigest(),'geometry_only_sha256':hashlib.sha256(res).hexdigest(),'original_geometry_buffer_hashes':hashes,'positions_and_indices_preserved_byte_identical':True,'original_size':len(data),'stripped_size':len(res),'original_vertices':positions['count'],'original_triangles':indices['count']//3,'omitted':'texture pixels, materials, normals, UVs only; unmodified original has all resources'},indent=2))

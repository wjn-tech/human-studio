import sys,json,pathlib,collections,hashlib
out=pathlib.Path(__file__).resolve().parent
shards=[json.loads((out/f'Strict_Quality_Shard_{i}.json').read_text()) for i in range(int(sys.argv[1]))]
rows=[r for s in shards for r in s['cases']]
inputs=json.loads((out/'strict_inputs/cases.json').read_text())
assert len({r['id'] for r in rows})==len(rows)==len(inputs['cases'])
assert set(r['id'] for r in rows)==set(r['id'] for r in inputs['cases'])
assert all(s['runtimeSourceSHA256']==inputs['runtimeSourceSHA256'] for s in shards)
equiv=all(r['pythonPass']==r['nativePass'] and r['pythonFailures']==r['nativeFailures'] and r['pythonBVH']==r['nativeBVH'] and r['allNewPairsEqual'] for r in rows)
report={
 'status':'PASS_EQUIVALENT' if equiv else 'FAIL_REGRESSION',
 'scope':'159 static actual JS native shapes compared against Python source with Blender 4.3.2 original validation/quality.py strict=True. Includes sampled BVH nonadjacent triangle contacts, not continuous collision or V2 head art/assembly validation.',
 'blenderVersion':shards[0]['blender'],'strictChecked':all(s['strictBVH'] for s in shards),'count':len(rows),'kinds':dict(collections.Counter(r['kind'] for r in rows)),
 'coordinatesAndHeadBitExactCount':sum(r['coordinatesAndHeadBitExact'] for r in rows),'sourceAndNativeSeparatelyCheckedCount':sum(not r['coordinatesAndHeadBitExact'] for r in rows),'allDecisionsEquivalent':equiv,'allNativePassed':all(r['nativePass'] for r in rows),'nativePassCount':sum(r['nativePass'] for r in rows),
 'sourcePassCount':sum(r['pythonPass'] for r in rows),'failureReasonsSource':dict(collections.Counter(f for r in rows for f in r['pythonFailures'])),
 'failureReasonsNative':dict(collections.Counter(f for r in rows for f in r['nativeFailures'])),
 'nonPassingStates':[{'id':r['id'],'pythonFailures':r['pythonFailures'],'nativeFailures':r['nativeFailures'],'pythonBVH':r['pythonBVH'],'nativeBVH':r['nativeBVH']} for r in rows if not(r['pythonPass'] and r['nativePass'])],
 'maxVertexDeltaM':max(r['vertexMaxDeltaM'] for r in rows),'maxHeadOffsetDeltaM':max(r['headOffsetDeltaM'] for r in rows),
 'maxNativeNewNonadjacentCandidates':max(r['nativeBVH']['new_nonadjacent_candidates'] for r in rows),'maxNewDegenerateTriangles':max(r['nativeReport']['new_degenerate_triangles'] for r in rows),'maxPossibleReversedTriangles':max(r['nativeReport']['possible_reversed_triangles'] for r in rows),'minEdgeRatioP01':min(r['nativeReport']['edge_length_ratio_P01_P50_P95_P99'][0] for r in rows),'maxEdgeRatioP99':max(r['nativeReport']['edge_length_ratio_P01_P50_P95_P99'][3] for r in rows),'maxAbsFloorShiftMM':max(abs(r['nativeReport']['floor_change_from_neutral_mm']) for r in rows),'maxLegacyP18HeadGapMM':max(r['nativeReport']['neck_gap_max_mm'] for r in rows),'warningsNative':dict(collections.Counter(w for r in rows for w in r['nativeWarnings'])),
 'neutralCandidateCount':rows[0]['nativeBVH']['neutral_candidates'],
 'runtimeSourceSHA256':inputs['runtimeSourceSHA256'],'cases':rows}
(out/'Strict_Quality_Parity_Report.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='cases'},indent=2))
if not equiv:sys.exit(1)

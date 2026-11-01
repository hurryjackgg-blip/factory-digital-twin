import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.context.view_layer.update()
CODES=["OUTFEED_001","CHECKWEIGH_001","PACKER_001","SEALER_001","TABLE_001"]

def islands(obj):
    bm=bmesh.new(); bm.from_mesh(obj.data)
    # 焊接重合顶点：逐面拆顶点的盒子否则会被当成多个零厚度连通块而误报悬空
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    bm.verts.ensure_lookup_table()
    seen=set(); out=[]; mw=obj.matrix_world
    for v in bm.verts:
        if v.index in seen: continue
        st=[v]; seen.add(v.index); cos=[]
        while st:
            c=st.pop(); cos.append(mw@c.co)
            for e in c.link_edges:
                o=e.other_vert(c)
                if o.index not in seen: seen.add(o.index); st.append(o)
        lo=Vector((min(p.x for p in cos),min(p.y for p in cos),min(p.z for p in cos)))
        hi=Vector((max(p.x for p in cos),max(p.y for p in cos),max(p.z for p in cos)))
        out.append((lo,hi,obj.name))
    bm.free(); return out

def touches(a,b,tol=0.001,eps=0.002):
    return (min(a[1].x,b[1].x)-max(a[0].x,b[0].x)>tol and
            min(a[1].y,b[1].y)-max(a[0].y,b[0].y)>tol and
            min(a[1].z,b[1].z)-max(a[0].z,b[0].z)>-eps)

for code in CODES:
    root=bpy.data.objects.get(code)
    if not root: print("MISSING",code); continue
    blocks=[]
    for o in root.children_recursive:
        if o.type=="MESH": blocks.extend(islands(o))
    sup=set(i for i,b in enumerate(blocks) if b[0].z<=0.002)
    ch=True
    while ch:
        ch=False
        for i in range(len(blocks)):
            if i in sup: continue
            for j in list(sup):
                if i!=j and touches(blocks[j],blocks[i]): sup.add(i); ch=True; break
    fl=[b for i,b in enumerate(blocks) if i not in sup]
    print(f"{code}: islands={len(blocks)} floating={len(fl)}")
    for lo,hi,n in sorted(fl,key=lambda b:-b[0].z)[:10]:
        print(f"  FLOAT z {lo.z:.3f}~{hi.z:.3f} x {lo.x:.3f}~{hi.x:.3f} y {lo.y:.3f}~{hi.y:.3f} {n}")

def bvh(o):
    mw=o.matrix_world
    return BVHTree.FromPolygons([mw@v.co for v in o.data.vertices],
                                [tuple(p.vertices) for p in o.data.polygons], all_triangles=False)
def bb(o):
    pts=[o.matrix_world@Vector(c) for c in o.bound_box]
    return (Vector((min(p.x for p in pts),min(p.y for p in pts),min(p.z for p in pts))),
            Vector((max(p.x for p in pts),max(p.y for p in pts),max(p.z for p in pts))))

# 包装段内部跨资产 + 与既有设备
all_assets={}
for code in CODES:
    r=bpy.data.objects.get(code)
    if r: all_assets[code]=set(r.children_recursive)|{r}
res=[]
for code in CODES:
    r=bpy.data.objects.get(code)
    if not r: continue
    mine=all_assets[code]
    for vo in [o for o in r.children_recursive if o.type=="MESH"]:
        vb=bb(vo)
        for oo in bpy.data.objects:
            if oo.type!="MESH" or oo in mine: continue
            if oo.name.startswith("DEMO_"): continue  # 演示用产品，不算设备干涉
            ob=bb(oo)
            if (min(vb[1].x,ob[1].x)-max(vb[0].x,ob[0].x)<=0.0005 or
                min(vb[1].y,ob[1].y)-max(vb[0].y,ob[0].y)<=0.0005 or
                min(vb[1].z,ob[1].z)-max(vb[0].z,ob[0].z)<=0.0005): continue
            try: ov=bvh(vo).overlap(bvh(oo))
            except Exception as e: continue
            if ov: res.append((code,vo.name,oo.name,len(ov)))
print(f"CROSS {len(res)}")
for c,a,b,n in res[:50]: print(f"  {c}: {a} <-> {b} tris={n}")

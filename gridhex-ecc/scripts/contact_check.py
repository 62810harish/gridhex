"""Run inside Blender after loading a trusted scene, or pass --demo. No file saves."""
import bpy,sys,json,argparse
from mathutils.bvhtree import BVHTree
from itertools import chain
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--demo',action='store_true')
p.add_argument('--pair',action='append',nargs=2,metavar=('MESH_A','MESH_B'))
p.add_argument('--start',type=int)
p.add_argument('--end',type=int)
p.add_argument('--step',type=int,default=1)
p.add_argument('--inventory',action='store_true')
a=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
s=bpy.context.scene
original=s.frame_current
def bvh(o,dg):
    ob=o.evaluated_get(dg);mesh=ob.to_mesh()
    try:
        mesh.calc_loop_triangles()
        coords=[ob.matrix_world @ v.co for v in mesh.vertices]
        triangles=[tuple(t.vertices) for t in mesh.loop_triangles]
        if not triangles:raise ValueError('Empty mesh '+o.name)
        return BVHTree.FromPolygons(coords,triangles,all_triangles=True)
    finally:ob.to_mesh_clear()
def sample(start,end,pairs):
    if a.step<1 or end<start:raise ValueError('Check start, step and end')
    for l,r in pairs:
        if l==r or any(x not in s.objects or s.objects[x].type!='MESH' for x in (l,r)):
            raise ValueError('Choose two distinct scene meshes. Use --inventory to see names.')
    frames=list(range(start,end+1,a.step))
    if frames[-1]!=end:frames.append(end)
    counts={k:[] for k in pairs}
    for frame in frames:
        s.frame_set(frame);dg=bpy.context.evaluated_depsgraph_get()
        trees={k:bvh(s.objects[k],dg) for k in set(chain.from_iterable(pairs))}
        for l,r in pairs:
            hits=trees[l].overlap(trees[r])
            if hits:counts[l,r].append([frame,len(hits)])
    return {'start':start,'end':end,'samples':len(frames),'surface_contacts':[{'objects':list(k),'frame_and_triangle_pairs':v} for k,v in counts.items()]}
def demo():
    if bpy.data.filepath or not bpy.app.background:raise ValueError('Use --background --factory-startup for the demo')
    from mathutils import Vector
    def box(name,loc,dims):
        bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
        o=bpy.context.object;o.name=name;o.dimensions=Vector(dims)
        bpy.context.view_layer.update()
        return o
    card=box('Card',(0,0,0),(2,.08,1))
    hand=box('Hand proxy',(.05,-.4,.05),(.42,.34,.25))
    def move(y):
        for i,offset in [(1,-.39),(2,y),(3,-.38)]:
            hand.location.y=offset;hand.keyframe_insert(data_path='location',frame=i)
    pair=[(hand.name,card.name)]
    move(-.1);bad=sample(1,3,pair)
    move(-.22);fixed=sample(1,3,pair)
    assert [x[0] for x in bad['surface_contacts'][0]['frame_and_triangle_pairs']]==[2]
    assert not fixed['surface_contacts'][0]['frame_and_triangle_pairs']
    return {'fixture':'Two boxes as hand and card proxies','before':bad,'after':fixed}
try:
    result={}
    if a.demo:result=demo()
    else:
        if a.inventory or not a.pair:
            result['meshes']=[x.name for x in s.objects if x.type=='MESH']
            result['rigs']={x.name:[b.name for b in x.pose.bones] for x in s.objects if x.type=='ARMATURE'}
        if a.pair:
            start=s.frame_start if a.start is None else a.start
            end=s.frame_end if a.end is None else a.end
            result.update(sample(start,end,[tuple(v) for v in a.pair]))
    print('GRIDHEX_REPORT '+json.dumps(result,ensure_ascii=True))
finally:s.frame_set(original)

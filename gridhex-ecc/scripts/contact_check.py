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
p.add_argument('--track', help='Measure displacement of this marker during the given interval')
anchor = p.add_mutually_exclusive_group()
anchor.add_argument('--vertex', type=int, help='Evaluated mesh vertex index on an object with stable topology')
anchor.add_argument('--bone', help='Evaluated pose bone head on the tracked armature')
p.add_argument('--relative-to', help='Reference object for a moving surface or prop')
p.add_argument('--tolerance', type=float, default=0.01, help='Maximum displacement in scene units')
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
def drift(start, end, name, threshold, relative=None, vertex=None, bone=None):
    """Track an evaluated point in world coordinates or a moving reference frame."""
    import math
    if a.step < 1 or end < start or not math.isfinite(threshold) or threshold < 0:
        raise ValueError("Check frames, step and nonnegative tolerance")
    if name not in s.objects or (relative and relative not in s.objects) or relative == name:
        raise ValueError("Choose a valid marker and a distinct reference object")
    frames = list(range(start, end + 1, a.step))
    if frames[-1] != end:
        frames.append(end)
    distances = []
    for f in frames:
        s.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        obj = s.objects[name].evaluated_get(dg)
        if vertex is not None:
            if obj.type != 'MESH' or vertex < 0:
                raise ValueError('Choose a nonnegative vertex on a mesh')
            mesh = obj.to_mesh()
            try:
                if vertex >= len(mesh.vertices):
                    raise ValueError('Vertex missing at frame ' + str(f))
                point = obj.matrix_world @ mesh.vertices[vertex].co
            finally:
                obj.to_mesh_clear()
        elif bone:
            if obj.type != 'ARMATURE' or bone not in obj.pose.bones:
                raise ValueError('Pose bone not found on armature')
            point = obj.matrix_world @ obj.pose.bones[bone].head
        else:
            point = obj.matrix_world.translation.copy()
        if relative:
            ref = s.objects[relative].evaluated_get(dg).matrix_world
            # Ignore scale so displacements stay in scene units, including on scaled props.
            point = ref.to_quaternion().inverted() @ (point - ref.translation)
        if f == start:
            origin = point.copy()
        delta = (point - origin).length
        if not math.isfinite(delta):
            raise ValueError("Non-finite position at frame " + str(f))
        distances.append((f, delta))
    peak = max(distances, key=lambda x: x[1])
    return dict(marker=name, vertex=vertex, bone=bone, relative_to=relative, start=start, end=end,
                samples=len(frames), tolerance=threshold, peak_frame=peak[0], max_distance=peak[1],
                first_over=next((f for f,d in distances if d > threshold),None),
                frames_over=[f for f,d in distances if d > threshold])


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
    for f in (1, 2, 3):
        hand.location.y = -.35
        hand.keyframe_insert(data_path='location', index=1, frame=f)
    # Two objects move together. The hand slips only on the middle frame.
    for f, x in ((1, 0), (2, .5), (3, 1)):
        for ob, dx in ((card, 0), (hand, .05 + (.08 if f == 2 else 0))):
            ob.location.x = x + dx
            ob.keyframe_insert(data_path='location', index=0, frame=f)
    slip = drift(1, 3, hand.name, .03, card.name, vertex=0)
    hand.location.x = .55
    hand.keyframe_insert(data_path='location', index=0, frame=2)
    held = drift(1, 3, hand.name, .03, card.name, vertex=0)
    assert slip['frames_over'] == [2] and not held['frames_over']
    return {'slipping':slip,'corrected_grip':held,'fixture':'Two boxes as hand and card proxies','before':bad,'after':fixed}
try:
    result={}
    if a.demo:result=demo()
    else:
        if not a.track and (a.relative_to or a.vertex is not None or a.bone):
            p.error('Tracking options require --track')
        if a.inventory or not (a.pair or a.track):
            result.update(start=s.frame_start, end=s.frame_end, fps=s.render.fps/s.render.fps_base)
            result['meshes']=[x.name for x in s.objects if x.type=='MESH']
            result['rigs']={x.name:[b.name for b in x.pose.bones] for x in s.objects if x.type=='ARMATURE'}
        if a.pair or a.track:
            start=s.frame_start if a.start is None else a.start
            end=s.frame_end if a.end is None else a.end
            if a.pair:
                result.update(sample(start,end,[tuple(v) for v in a.pair]))
            if a.track:
                result['drift'] = drift(start,end,a.track,a.tolerance,a.relative_to,a.vertex,a.bone)
    print('GRIDHEX_REPORT '+json.dumps(result,ensure_ascii=True))
finally:s.frame_set(original)

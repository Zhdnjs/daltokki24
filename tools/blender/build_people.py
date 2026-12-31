"""Microsoft Rocketbox(MIT) 인물 FBX를 게임용 GLB로 줄이고, 걷기·서기·앉기 동작을 같은 뼈대로 옮긴다.
blender -b --factory-startup -P tools/blender/build_people.py -- <원본 폴더> <출력 폴더>"""
import bpy, sys, os, math
from mathutils import Matrix, Vector
A = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = A[0], os.path.abspath(A[1])
PEOPLE = 'Male_Adult_17 Female_Adult_12 Business_Male_01 Business_Male_06 Business_Female_04 Business_Female_02 Male_Adult_03 Male_Adult_10 Male_Adult_06 Male_Adult_20 Female_Adult_05 Female_Adult_09'.split()
# 이름: (파일, 시작 프레임, 끝 프레임(0=끝까지), 프레임 간격)
CLIPS = {'walk': ('walk_neutral', 1, 0, 1), 'idle': ('idle_neutral_02', 1, 181, 6), 'sit': ('sit_chair_breathe_01', 1, 181, 6)}
VEST = ('Male_Adult_20', 'Female_Adult_09'); HELMET = ('Male_Adult_17',)  # 직원 조끼, 배달 헬멧을 붙일 인물
TRIS = 6200; sc = bpy.context.scene; sc.render.fps = 30
os.makedirs(OUT, exist_ok=True)

def fbx(f):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=f'{SRC}/{f}'); new = [o for o in bpy.data.objects if o not in before]
    return next(o for o in new if o.type == 'ARMATURE'), [o for o in new if o.type == 'MESH'], new
def person(name):
    rig, meshes, new = fbx(name + '.fbx'); me = meshes[0]
    rig.animation_data_clear()
    for b in rig.pose.bones: b.matrix_basis = Matrix()
    for o in new:
        if o not in (rig, me): bpy.data.objects.remove(o)
    bpy.ops.object.select_all(action='DESELECT'); w = me.matrix_world.copy(); me.parent = None; me.matrix_world = w
    for o in (rig, me): o.select_set(True)
    bpy.context.view_layer.objects.active = rig; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    # 표정 뼈는 쓰지 않으므로 가중치를 머리로 합친다
    bones = rig.data.bones; face = {b.name for b in bones['Bip01 Head'].children_recursive}; g = me.vertex_groups; head = g['Bip01 Head']; ids = {x.index for x in g if x.name in face}
    for v in me.data.vertices:
        s = sum(e.weight for e in v.groups if e.group in ids)
        if s: head.add([v.index], s, 'ADD')
    for n in face:
        if n in g: g.remove(g[n])
    bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
    for n in face: rig.data.edit_bones.remove(rig.data.edit_bones[n])
    bpy.ops.object.mode_set(mode='OBJECT')
    extra = [vest(rig, me)] if name in VEST else [helmet(rig, me)] if name in HELMET else []
    # 얼굴은 남기고 옷과 손 위주로 면을 줄인다
    n = sum(len(p.vertices) - 2 for p in me.data.polygons)
    if n * .8 > TRIS or n > TRIS * 1.1:
        keep = me.vertex_groups.new(name='_keep'); fine = {g['Bip01 Head'].index}
        keep.add([v.index for v in me.data.vertices if any(e.group in fine and e.weight > .4 for e in v.groups)], .6, 'REPLACE')
        d = me.modifiers.new('d', 'DECIMATE'); d.ratio = max(.76, TRIS / n); d.vertex_group = '_keep'; d.invert_vertex_group = True; d.use_collapse_triangulate = True
        me.modifiers.move(len(me.modifiers) - 1, 0); bpy.context.view_layer.objects.active = me; bpy.ops.object.modifier_apply(modifier='d'); me.vertex_groups.remove(me.vertex_groups['_keep'])
    if not any(m.type == 'ARMATURE' for m in me.modifiers): me.modifiers.new('a', 'ARMATURE').object = rig
    w = me.matrix_world.copy(); me.parent = rig; me.matrix_world = w
    for p in me.data.polygons: p.use_smooth = True
    for i, m in enumerate(list(me.data.materials)):  # 텍스처는 게임에서 이름으로 붙인다
        n = m.name.split('_')[-1].split('.')[0]; m.name = 'old'; me.data.materials[i] = bpy.data.materials.new(n)
    me.name = me.data.name = 'body'; rig.name = name
    return rig, me, extra
def part(name, me, rig, verts, faces, weights):
    d = bpy.data.meshes.new(name); d.from_pydata(verts, [], faces); o = bpy.data.objects.new(name, d); sc.collection.objects.link(o); d.materials.append(bpy.data.materials.new(name))
    for p in d.polygons: p.use_smooth = True
    for i, ws in enumerate(weights):
        for n, w in ws: (o.vertex_groups.get(n) or o.vertex_groups.new(name=n)).add([i], w, 'REPLACE')
    o.parent = rig; o.modifiers.new('a', 'ARMATURE').object = rig; return o
def vest(rig, me):
    """몸통 면을 복사해 바깥으로 띄운 직원 조끼"""
    d = me.data; G = me.vertex_groups; ok = set(); W = {}
    lo = rig.data.bones['Bip01 Pelvis'].head_local.z - .03; hi = rig.data.bones['Bip01 Neck'].head_local.z + .03
    body = {p.index for p in d.polygons if 'body' in d.materials[p.material_index].name}
    for v in d.vertices:
        W[v.index] = [(G[e.group].name, e.weight) for e in v.groups if e.weight > .01]
        if lo < v.co.z < hi and sum(w for n, w in W[v.index] if any(k in n for k in ('Arm', 'arm', 'Hand', 'Finger'))) < .5 and not (v.co.z > hi - .05 and abs(v.co.x) < .06): ok.add(v.index)
    F = [tuple(p.vertices) for p in d.polygons if p.index in body and all(i in ok for i in p.vertices)]; use = sorted({i for f in F for i in f}); ix = {v: i for i, v in enumerate(use)}
    return part('vest', me, rig, [d.vertices[i].co + d.vertices[i].normal * .014 for i in use], [[ix[i] for i in f] for f in F], [W[i] for i in use])
def helmet(rig, me):
    h = rig.data.bones['Bip01 Head'].head_local; c = Vector((h.x, h.y - .012, h.z + .105)); V, F = [], []; N, M = 32, 14
    for j in range(M + 1):
        t = j / M
        for i in range(N):
            a = i / N * 2 * math.pi; front = max(0, -math.sin(a)); b = math.pi * (.62 - .2 * front ** 2) * t
            V.append(c + Vector((math.sin(b) * math.cos(a) * .128, math.sin(b) * math.sin(a) * .15, math.cos(b) * .15)))
    F = [(j * N + i, (j + 1) * N + i, (j + 1) * N + (i + 1) % N, j * N + (i + 1) % N) for j in range(M) for i in range(N)]
    return part('helmet', me, rig, V, F, [[('Bip01 Head', 1)]] * len(V))
def wipe():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    for c in (bpy.data.meshes, bpy.data.materials, bpy.data.armatures, bpy.data.actions, bpy.data.images): [c.remove(x) for x in list(c)]
def bake(rig, clip, sex):
    """동작 파일의 부모 기준 회전을 그대로 rig에 옮긴다. 제자리 동작이 되도록 골반의 수평 이동은 뺀다."""
    f, a, b, step = CLIPS[clip]; src, _, new = fbx(f'{sex}_{f}.max.fbx'); act = src.animation_data.action; b = min(b or int(act.frame_range[1]), int(act.frame_range[1]))
    rig.animation_data_create(); rig.animation_data.action = bpy.data.actions.new(clip); order = [x for x in rig.pose.bones]
    rest = {x.name: (x.parent.bone.matrix_local.inverted() @ x.bone.matrix_local if x.parent else x.bone.matrix_local.copy()) for x in order}
    P = 'Bip01 Pelvis'; n = 0
    for fr in range(a, b + 1, step):
        sc.frame_set(fr); bpy.context.view_layer.update()
        for x in order:
            s = src.pose.bones[x.name]
            if x.name == P: w = src.matrix_world @ s.matrix; T = Matrix.LocRotScale(Vector((rest[P].translation.x, rest[P].translation.y, w.translation.z)), w.to_quaternion(), None)
            else: q = (s.parent.matrix.inverted() @ s.matrix).to_quaternion(); T = Matrix.LocRotScale(rest[x.name].translation, q, None)
            B = rest[x.name].inverted() @ T; x.rotation_mode = 'QUATERNION'; q = B.to_quaternion()
            if n and q.dot(x.rotation_quaternion) < 0: q.negate()
            x.rotation_quaternion = q; x.keyframe_insert('rotation_quaternion', frame=1 + n * step)
            if x.name == P: x.location = B.translation; x.keyframe_insert('location', frame=1 + n * step)
        n += 1
    A_ = rig.animation_data.action; print('CLIP', sex, clip, n, 'keys', 'pelvis z', round(w.translation.z, 3)); rig.animation_data.action = None
    t = rig.animation_data.nla_tracks.new(); t.name = clip; t.strips.new(clip, 1, A_); t.mute = True
    for o in new: bpy.data.objects.remove(o)
    return A_
def export(path, objs, anim):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objs]
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_materials='EXPORT', export_animations=anim, export_animation_mode='NLA_TRACKS' if anim else 'ACTIONS', export_optimize_animation_size=True, export_skins=True, export_morph=False, export_tangents=False, export_force_sampling=False if anim else True)
    print('OUT', os.path.basename(path), os.path.getsize(path) >> 10, 'KB')

for sex, who in (('m', 'Male_Adult_06'), ('f', 'Female_Adult_05')):
    wipe(); rig, me, _ = person(who); [bake(rig, c, sex) for c in CLIPS]; bpy.data.objects.remove(me)
    for t in rig.animation_data.nla_tracks: t.mute = False
    [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o != rig]; export(f'{OUT}/motion_{sex}.glb', [rig], True)
for name in PEOPLE:
    wipe(); rig, me, extra = person(name); export(f'{OUT}/{name.lower()}.glb', [rig, me, *extra], False)
    print('PERSON', name, len(me.data.polygons), 'faces', len(rig.data.bones), 'bones', round(me.dimensions.z, 2), 'm', [m.name for m in me.data.materials])

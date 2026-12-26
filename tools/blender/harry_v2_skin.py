"""HarryV2 skin: split the body mesh into a head material slot (new cylindrical UVs, own 2048 map) and a body slot (MakeHuman UVs),
bake the MakeHuman colour map + ambient occlusion + region masks onto the head UVs, and compose the final textures
(albedo / tangent normal / mask: R metallic, G occlusion, A smoothness) with harry_v2_tex.
   import harry_v2_skin as hs"""
import os, sys, math
import numpy as np
import bpy, bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harry_v2_tex as T

HEAD_RES = 2048
SKIN_SRC = None          # set by caller: path of the MakeHuman diffuse PNG


# ---------------------------------------------------------------- landmarks
def landmarks(m, eyes):
    """Face landmarks (world coordinates) measured on the masked body mesh."""
    vs = [v.co.copy() for v in m.data.vertices]
    eyeL, eyeR = eyes['l'][0], eyes['r'][0]
    z_eye = (eyeL.z + eyeR.z) / 2
    nose = min((v for v in vs if abs(v.x) < 0.01 and z_eye - 0.07 < v.z < z_eye + 0.01), key=lambda v: v.y)
    chin = min((v for v in vs if abs(v.x) < 0.02 and v.y < nose.y + 0.05 and v.z > z_eye - 0.14), key=lambda v: v.z)
    top = max(vs, key=lambda v: v.z)
    lips = None
    if 'lips' in m.vertex_groups:
        gi = m.vertex_groups['lips'].index
        pts = [v.co.copy() for v in m.data.vertices if any(g.group == gi and g.weight > 0.3 for g in v.groups)]
        lips = sum(pts, Vector()) / len(pts)
    # cross-section centre y(z): used as the axis of the cylindrical head mapping
    zs = np.arange(1.0, top.z + 0.02, 0.01)
    cys = []
    for z in zs:
        sel = [v for v in vs if abs(v.z - z) < 0.006 and abs(v.x) < 0.075]
        cys.append((min(v.y for v in sel) + max(v.y for v in sel)) / 2 if sel else (cys[-1] if cys else -0.05))
    cys = np.array(cys)
    k = np.ones(5) / 5
    cys = np.convolve(np.pad(cys, 2, mode='edge'), k, mode='valid')
    ears = {}
    if 'ears' in m.vertex_groups:
        gi = m.vertex_groups['ears'].index
        for side, sg in (('l', 1), ('r', -1)):
            pts = [v.co.copy() for v in m.data.vertices if any(g.group == gi and g.weight > 0.3 for g in v.groups) and v.co.x * sg > 0]
            ears[side] = sum(pts, Vector()) / len(pts)
    return dict(eyeL=eyeL, eyeR=eyeR, z_eye=z_eye, nose=nose, chin=chin, top=top, lips=lips, cz=zs, cy=cys, ears=ears,
                z_cut=chin.z - 0.052)


def axis_y(lm, z):
    return float(np.interp(z, lm['cz'], lm['cy']))


# ---------------------------------------------------------------- head UV mapping (cylindrical, front-weighted)
def _u_of_phi(phi_deg):
    a = abs(phi_deg)
    if a <= 80.0:
        o = 0.35 * a / 80.0
    elif a <= 130.0:
        o = 0.35 + 0.10 * (a - 80.0) / 50.0
    else:
        o = 0.45 + 0.05 * (a - 130.0) / 50.0
    return 0.5 + math.copysign(o, phi_deg)


def _v_of_z(lm, z):
    zc, zch, zt = lm['z_cut'], lm['chin'].z, lm['top'].z
    zb = lm['z_eye'] + 0.075             # top of the face zone: hairline / forehead
    if z <= zch:
        return 0.00 + 0.07 * (z - zc) / max(1e-6, zch - zc)
    if z <= zb:
        return 0.07 + 0.75 * (z - zch) / (zb - zch)
    return 0.82 + 0.18 * min(1.0, (z - zb) / max(1e-6, zt - zb))


def head_uv_of(lm, co, poly_side):
    """UV of a point for the head map. poly_side = +1/-1 decides which end of the seam (back centre line) a centre-line vertex takes."""
    cy = axis_y(lm, co.z)
    dx, dy = co.x, -(co.y - cy)
    if abs(dx) < 1e-5 and dy < 0:                # on the back centre line: belongs to the seam on the polygon's side
        phi = 180.0 * poly_side
    else:
        phi = math.degrees(math.atan2(dx, dy))
    return (_u_of_phi(phi), _v_of_z(lm, co.z))


def split_and_uv(m, lm):
    """Material slot 0 = head (z above the neck cut), 1 = body. UV layer 'UVMap' = new head UVs on head faces, MakeHuman UVs on body faces.
    The original UVs are kept in 'UVOrig'."""
    me = m.data
    orig = me.uv_layers[0]
    orig.name = 'UVOrig'
    new = me.uv_layers.new(name='UVMap')
    for i, l in enumerate(me.loops):
        new.data[i].uv = orig.data[i].uv
    head_faces = 0
    for p in me.polygons:
        c = p.center
        if c.z > lm['z_cut']:
            p.material_index = 0
            head_faces += 1
            side = 1 if c.x >= 0 else -1
            for li in p.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                new.data[li].uv = head_uv_of(lm, co, side)
        else:
            p.material_index = 1
    me.uv_layers.active = new
    # make UVMap the first layer for exporters: swap order by renaming is not possible; the FBX exporter writes all layers, Unity uses the first
    print('head faces', head_faces, 'of', len(me.polygons))
    return head_faces


# ---------------------------------------------------------------- region fields (per vertex scalars -> baked into head UV space)
def gauss(co, centre, sx, sy, sz):
    d = co - centre
    return math.exp(-0.5 * ((d.x / sx) ** 2 + (d.y / sy) ** 2 + (d.z / sz) ** 2))


def region_fields(m, lm):
    me = m.data
    z_eye, nose, eyeL, eyeR = lm['z_eye'], lm['nose'], lm['eyeL'], lm['eyeR']
    lips_w = {}
    if 'lips' in m.vertex_groups:
        gi = m.vertex_groups['lips'].index
        for v in me.vertices:
            for g in v.groups:
                if g.group == gi:
                    lips_w[v.index] = g.weight
    ears_w = {}
    if 'ears' in m.vertex_groups:
        gi = m.vertex_groups['ears'].index
        for v in me.vertices:
            for g in v.groups:
                if g.group == gi:
                    ears_w[v.index] = g.weight
    fields = {k: [0.0] * len(me.vertices) for k in ('cheek', 'nose', 'ears', 'lips', 'orbit', 'tzone', 'lid', 'scalp', 'brow')}
    for v in me.vertices:
        co = v.co
        if co.z < lm['z_cut'] - 0.02:
            continue
        front = co.y < lm['nose'].y + 0.075
        ch = 0.0
        for sg in (1, -1):
            ch = max(ch, gauss(co, Vector((0.040 * sg, nose.y + 0.045, z_eye - 0.050)), 0.026, 0.05, 0.022))
        fields['cheek'][v.index] = ch if front else 0.0
        n = gauss(co, Vector((0, nose.y + 0.004, nose.z + 0.004)), 0.014, 0.03, 0.016)
        for sg in (1, -1):
            n = max(n, 0.8 * gauss(co, Vector((0.016 * sg, nose.y + 0.015, nose.z + 0.001)), 0.009, 0.03, 0.009))
        fields['nose'][v.index] = n if front else 0.0
        fields['ears'][v.index] = min(1.0, ears_w.get(v.index, 0.0) * 1.2)
        fields['lips'][v.index] = lips_w.get(v.index, 0.0)
        o = 0.0
        for sg in (1, -1):
            o = max(o, gauss(co, Vector((0.029 * sg, eyeL.y - 0.012, z_eye - 0.017)), 0.020, 0.03, 0.009))
        fields['orbit'][v.index] = o if front else 0.0
        fields['tzone'][v.index] = (gauss(co, Vector((0, nose.y + 0.02, z_eye + 0.045)), 0.03, 0.05, 0.03) * 0.8 +
                                    gauss(co, Vector((0, nose.y + 0.005, z_eye - 0.025)), 0.012, 0.04, 0.035)) if front else 0.0
        l = 0.0
        for sg in (1, -1):
            l = max(l, gauss(co, Vector((0.028 * sg, eyeL.y - 0.01, z_eye + 0.004)), 0.019, 0.025, 0.007))
        fields['lid'][v.index] = l if front else 0.0
        # hair region: above a hairline that dips at the temples and drops behind the ears
        hl_front = z_eye + 0.058 - 3.2 * max(0.0, abs(co.x) - 0.03) ** 1.0 * 0.12
        cyz = axis_y(lm, co.z)
        if co.y < cyz - 0.01:
            s = (co.z - hl_front) / 0.006
        else:
            s = (co.z - (z_eye - 0.075)) / 0.006
        fields['scalp'][v.index] = 1.0 / (1.0 + math.exp(-s)) if abs(co.x) < 0.095 else 1.0
    return fields


# ---------------------------------------------------------------- baking
def _bake_image(ob, name, material_builder, bake_type='EMIT', samples=1, margin=16, res=HEAD_RES, float_buf=True):
    img = bpy.data.images.new(name, res, res, alpha=False, float_buffer=float_buf)
    img.colorspace_settings.name = 'Non-Color'
    mat = bpy.data.materials.new('bake_' + name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    material_builder(nt, out)
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = img
    tex.select = True
    nt.nodes.active = tex
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = False
    sc.cycles.bake_type = bake_type
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type=bake_type, margin=margin, margin_type='EXTEND', use_clear=True)
    n = res * res
    buf = np.empty(n * 4, np.float32)
    img.pixels.foreach_get(buf)
    arr = buf.reshape(res, res, 4)[::-1].copy()          # row 0 = top
    bpy.data.images.remove(img)
    bpy.data.materials.remove(mat)
    return arr


def bake_head_maps(m, lm, fields, skin_src):
    """-> dict of float arrays (res,res,C), row 0 = top: 'diff' (raw sRGB values of the MakeHuman map on the head UVs), 'ao', region masks."""
    # temp object with only the head faces, UVMap = head UVs; MakeHuman UVs available as UVOrig
    me = m.data.copy()
    bm = bmesh.new()
    bm.from_mesh(me)
    drop = [f for f in bm.faces if f.material_index != 0]
    bmesh.ops.delete(bm, geom=drop, context='FACES')
    bm.to_mesh(me)
    bm.free()
    tmp = bpy.data.objects.new('bake_tmp', me)
    bpy.context.scene.collection.objects.link(tmp)
    tmp.matrix_world = m.matrix_world
    # region colour attributes (point domain)
    names = [('regA', ('cheek', 'nose', 'ears')), ('regB', ('lips', 'orbit', 'tzone')), ('regC', ('lid', 'scalp', 'brow'))]
    for an, chans in names:
        me.color_attributes.new(an, 'FLOAT_COLOR', 'POINT')
    # the vertex indices changed after deleting faces: rebuild fields by position lookup
    pos_key = lambda co: (round(co.x, 5), round(co.y, 5), round(co.z, 5))
    src_idx = {pos_key(v.co): v.index for v in m.data.vertices}
    for an, chans in names:
        ca = me.color_attributes[an]
        for v in me.vertices:
            i = src_idx.get(pos_key(v.co))
            ca.data[v.index].color = tuple(fields[c][i] if i is not None else 0.0 for c in chans) + (1.0,)
    out = {}
    me.uv_layers.active = me.uv_layers['UVMap']
    me.uv_layers['UVMap'].active_render = True

    def mb_diff(nt, outn):
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(skin_src, check_existing=True)
        t.image.colorspace_settings.name = 'Non-Color'
        t.interpolation = 'Cubic'
        uvn = nt.nodes.new('ShaderNodeUVMap')
        uvn.uv_map = 'UVOrig'
        nt.links.new(uvn.outputs['UV'], t.inputs['Vector'])
        em = nt.nodes.new('ShaderNodeEmission')
        nt.links.new(t.outputs['Color'], em.inputs['Color'])
        nt.links.new(em.outputs['Emission'], outn.inputs['Surface'])
    out['diff'] = _bake_image(tmp, 'bk_diff', mb_diff)[..., :3]
    for an, chans in names:
        def mb_reg(nt, outn, an=an):
            at = nt.nodes.new('ShaderNodeAttribute')
            at.attribute_name = an
            em = nt.nodes.new('ShaderNodeEmission')
            nt.links.new(at.outputs['Color'], em.inputs['Color'])
            nt.links.new(em.outputs['Emission'], outn.inputs['Surface'])
        r = _bake_image(tmp, 'bk_' + an, mb_reg)[..., :3]
        for k, c in enumerate(chans):
            out[c] = r[..., k]

    # ambient occlusion: head + eyes etc. stay in the scene so sockets are shaded correctly
    def mb_ao(nt, outn):
        bs = nt.nodes.new('ShaderNodeBsdfDiffuse')
        nt.links.new(bs.outputs['BSDF'], outn.inputs['Surface'])
    sc = bpy.context.scene
    if sc.world is None:
        sc.world = bpy.data.worlds.new('bakeworld')
    sc.world.light_settings.distance = 0.045
    # only the eyes and the lower body occlude: eyelashes/eyebrow cards and hair must not (they are opaque quads here)
    keep = ('Harry_Eyes',)
    body_part = _body_occluder(m, lm)
    saved = {o.name: o.hide_render for o in sc.objects}
    for o in sc.objects:
        o.hide_render = not (o.name in keep or o is body_part or o is tmp)
    ao = _bake_image(tmp, 'bk_ao', mb_ao, bake_type='AO', samples=96)[..., 0]
    for o in sc.objects:
        if o.name in saved:
            o.hide_render = saved[o.name]
    bpy.data.objects.remove(body_part, do_unlink=True)
    out['ao'] = ao
    # mask of faces actually covered (UV coverage) for padding decisions
    bpy.data.objects.remove(tmp, do_unlink=True)
    bpy.data.meshes.remove(me)
    return out


def _body_occluder(m, lm):
    me = m.data.copy()
    bm = bmesh.new()
    bm.from_mesh(me)
    drop = [f for f in bm.faces if f.material_index == 0]
    bmesh.ops.delete(bm, geom=drop, context='FACES')
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new('bake_body', me)
    bpy.context.scene.collection.objects.link(ob)
    ob.matrix_world = m.matrix_world
    return ob


def scar_uv_points(m, lm, side=-1):
    """Lightning bolt on the forehead: 3D points on the skin (character's right = -X side), returned in head UV space."""
    z_eye = lm['z_eye']
    # polyline in metres (dx, dz) relative to the start, at Harry's scale: ~3.2 cm tall, 1.4 cm wide bolt
    pts = [(0.000, 0.000), (-0.005, -0.010), (0.003, -0.013), (-0.002, -0.0235), (0.006, -0.0265), (-0.003, -0.034)]
    cx = side * 0.022            # slightly right of the centre line
    z0 = z_eye + 0.056
    from mathutils.bvhtree import BVHTree
    bm = bmesh.new()
    bm.from_mesh(m.data)
    tree = BVHTree.FromBMesh(bm)
    res = []
    for dx, dz in pts:
        x, z = cx + dx * (-side), z0 + dz
        hit = tree.ray_cast(Vector((x, lm['nose'].y - 0.3, z)), Vector((0, 1, 0)))
        co = hit[0] if hit[0] is not None else Vector((x, lm['nose'].y + 0.03, z))
        res.append(head_uv_of(lm, co, 1 if x >= 0 else -1))
    bm.free()
    return res

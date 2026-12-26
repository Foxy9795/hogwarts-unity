"""Authored locomotion clips for the MPFB 'game_engine' rig: idle, walk, run, air.
All rotations are applied about character-space axes (derived from the rig itself), so no bone-axis convention is assumed."""
import math, os
import bpy
from mathutils import Matrix, Vector


MIXAMO = {'pelvis': 'Hips', 'spine_01': 'Spine', 'spine_02': 'Spine1', 'spine_03': 'Spine2', 'neck_01': 'Neck', 'head': 'Head',
          'clavicle_l': 'LeftShoulder', 'clavicle_r': 'RightShoulder', 'upperarm_l': 'LeftArm', 'upperarm_r': 'RightArm',
          'lowerarm_l': 'LeftForeArm', 'lowerarm_r': 'RightForeArm', 'hand_l': 'LeftHand', 'hand_r': 'RightHand',
          'thigh_l': 'LeftUpLeg', 'thigh_r': 'RightUpLeg', 'calf_l': 'LeftLeg', 'calf_r': 'RightLeg',
          'foot_l': 'LeftFoot', 'foot_r': 'RightFoot', 'ball_l': 'LeftToeBase', 'ball_r': 'RightToeBase'}


class BoneMap:
    """Pose bones addressed by the MPFB 'game engine' names; resolves to Mixamo names when the rig uses those."""
    def __init__(self, rig):
        self.bones = rig.pose.bones
        self.mix = 'pelvis' not in self.bones and 'Hips' in self.bones

    def __getitem__(self, name):
        return self.bones[MIXAMO.get(name, name) if self.mix else name]

    def __iter__(self):
        return iter(self.bones)


class Poser:
    def __init__(self, rig):
        self.rig = rig
        self.pb = BoneMap(rig)
        for b in self.pb:
            b.rotation_mode = 'QUATERNION'
        up = Vector((0, 0, 1))
        fw = self.head('ball_l') - self.head('foot_l')
        fw.z = 0
        self.fwd = fw.normalized()
        self.right = self.fwd.cross(up).normalized()
        self.up = up
        # which character side each bone is on (+1 = the character's right)
        self.side = {n: (1 if (self.head(n) - self.head('pelvis')).dot(self.right) > 0 else -1)
                     for n in ('upperarm_l', 'upperarm_r', 'thigh_l', 'thigh_r')}
        ua = self.pb['upperarm_l']
        v = (Vector(ua.tail) - Vector(ua.head)).normalized()
        self.rest_arm_angle = math.degrees(math.acos(max(-1.0, min(1.0, v.dot(-up)))))
        print('AXES fwd', tuple(round(x, 2) for x in self.fwd), 'right', tuple(round(x, 2) for x in self.right),
              'sides', self.side, 'rest arm angle from vertical', round(self.rest_arm_angle, 1))

    def head(self, name):
        return Vector(self.pb[name].head)

    def reset(self):
        for b in self.pb:
            b.location = (0, 0, 0)
            b.rotation_quaternion = (1, 0, 0, 0)
        bpy.context.view_layer.update()

    def rot(self, name, axis, deg):
        if abs(deg) < 1e-4:
            return
        b = self.pb[name]
        h = Vector(b.head)
        R = Matrix.Rotation(math.radians(deg), 4, axis)
        b.matrix = Matrix.Translation(h) @ R @ Matrix.Translation(-h) @ b.matrix
        bpy.context.view_layer.update()

    def drop(self, name, dz):
        b = self.pb[name]
        b.matrix = Matrix.Translation((0, 0, dz)) @ b.matrix
        bpy.context.view_layer.update()

    def straighten(self, name, bend):
        """Rotate a forearm about the character's right axis until it points `bend` degrees forward of straight down."""
        b = self.pb[name]
        def cur():
            v = Vector(b.tail) - Vector(b.head)
            return math.degrees(math.atan2(v.dot(self.fwd), -v.dot(self.up)))
        ang = cur()
        saved = b.matrix.copy()
        self.rot(name, self.right, ang - bend)
        if abs(cur() - bend) > abs(ang - bend):
            b.matrix = saved
            bpy.context.view_layer.update()
            self.rot(name, self.right, -(ang - bend))

    def key(self, frame):
        for b in self.pb:
            b.keyframe_insert('location', frame=frame)
            b.keyframe_insert('rotation_quaternion', frame=frame)


def curl_hands(P, deg):
    """Relaxed, slightly curled fingers (and a drawn-in thumb) so the hands stop reading as flat mittens."""
    for side in ('Left', 'Right'):
        sd = 1 if side == 'Right' else -1
        for finger, k in (('Index', 0.8), ('Middle', 1.0), ('Ring', 1.1), ('Pinky', 1.2), ('Thumb', 0.5)):
            for j in (1, 2, 3):
                nm = '%sHand%s%d' % (side, finger, j)
                if nm in P.pb.bones:
                    P.rot(nm, P.right, CURL_SIGN * deg * k * (0.8 if j == 1 else 1.0))


CURL_SIGN = 1.0


def pose_locomotion(P, ph, swing, knee, arm_swing, lean, bob, elbow, twist):
    """ph = gait phase in radians; the rest are amplitudes in degrees (bob in metres)."""
    s = math.sin(ph)
    R, F = P.right, P.fwd
    hang = P.rest_arm_angle + 1.0
    P.reset()
    P.rot('pelvis', R, lean * 0.4)
    P.rot('spine_01', R, lean * 0.6)
    P.rot('spine_02', P.up, twist * s)
    P.rot('spine_03', R, lean * 0.3)
    P.rot('head', R, -lean * 0.6)
    P.rot('head', P.up, -twist * s * 0.8)
    for side, sg in (('l', 1), ('r', -1)):
        ua, fa = 'upperarm_' + side, 'lowerarm_' + side
        sd = P.side[ua]
        P.rot('clavicle_' + side, F, -sd * 3.0)
        P.rot(ua, F, sd * hang)                                  # hang down from the A pose
        P.rot(ua, R, -sg * s * arm_swing)                        # swing against the legs
        P.straighten(fa, elbow * 0.5 + max(0.0, -sg * s) * elbow * 0.6)   # relaxed elbow, more bend on the forward swing
        P.rot('thigh_' + side, R, sg * s * swing)
        flex = max(0.0, math.sin(ph + (0.0 if sg > 0 else math.pi) + 1.3)) * knee
        P.rot('calf_' + side, R, -flex)
        P.rot('foot_' + side, R, -sg * s * swing * 0.35 + flex * 0.35)
    curl_hands(P, 28.0)
    if bob:
        P.drop('pelvis', -abs(math.cos(ph)) * bob)


def make_action(P, name, frames, fn):
    act = bpy.data.actions.new(name)
    P.rig.animation_data_create()
    P.rig.animation_data.action = act
    for f in frames:
        bpy.context.scene.frame_set(f)
        fn(f)
        P.key(f)
    return act


def make_actions(rig):
    P = Poser(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='POSE')
    bpy.context.scene.render.fps = 30

    n = 18   # walk: 0.6 s per cycle
    make_action(P, 'walk', range(1, n + 2), lambda f: pose_locomotion(P, (f - 1) / n * math.tau, 21, 20, 18, 4, 0.02, 16, 3))
    n = 12   # run: 0.4 s per cycle
    make_action(P, 'run', range(1, n + 2), lambda f: pose_locomotion(P, (f - 1) / n * math.tau, 42, 52, 44, 10, 0.035, 55, 6))

    def idle(f):
        t = (f - 1) / 60.0 * math.tau
        pose_locomotion(P, 0.0, 0, 0, 0, 5, 0, 12, 0)
        P.rot('head', P.right, 3.0)
        P.rot('clavicle_l', P.fwd, 5.0)
        P.rot('clavicle_r', P.fwd, -5.0)
        P.rot('spine_03', P.right, math.sin(t) * 1.2)
        P.rot('head', P.right, -math.sin(t) * 0.8)
        P.rot('head', P.up, math.sin(t * 0.5) * 3.0)
    make_action(P, 'idle', range(1, 62, 6), idle)

    def air(f):
        pose_locomotion(P, 0.0, 0, 0, 0, 4, 0, 20, 0)
        P.rot('thigh_l', P.right, 38)
        P.rot('calf_l', P.right, -55)
        P.rot('thigh_r', P.right, -14)
        P.rot('calf_r', P.right, -30)
        P.rot('upperarm_l', P.right, 40)
        P.rot('upperarm_r', P.right, 40)
    make_action(P, 'air', [1, 2], air)
    bpy.ops.object.mode_set(mode='OBJECT')
    return P


def render_poses(P, outdir):
    """Contact sheet: walk (side), run (side), idle (front), air (side)."""
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'
    sc.render.resolution_x, sc.render.resolution_y = 500, 600
    sc.world = bpy.data.worlds.new('w2')
    sc.world.color = (0.6, 0.65, 0.7)
    center = Vector((0, 0, 0.62))
    shots = [('walk', 5, P.right), ('run', 4, P.right), ('idle', 1, -P.fwd), ('air', 1, P.right)]
    files = []
    for name, frame, d in shots:
        P.rig.animation_data.action = bpy.data.actions[name]
        sc.frame_set(frame)
        bpy.context.view_layer.update()
        cam = bpy.data.objects.new('cam_' + name, bpy.data.cameras.new('cam_' + name))
        sc.collection.objects.link(cam)
        cam.location = center + d * 3.2
        cam.rotation_euler = (center - cam.location).to_track_quat('-Z', 'Y').to_euler()
        cam.data.lens = 50
        sc.camera = cam
        f = os.path.join(outdir, 'pose_' + name + '.png')
        sc.render.filepath = f
        bpy.ops.render.render(write_still=True)
        files.append(f)
    return files


def report(P, label):
    def ang(name):
        b = P.pb[name]
        v = (Vector(b.tail) - Vector(b.head)).normalized()
        down = math.degrees(math.acos(max(-1, min(1, v.dot(-P.up)))))
        fwd = round(v.dot(P.fwd), 2)
        side = round(v.dot(P.right), 2)
        return f'{name}: {down:5.1f}deg from down, fwd {fwd:+.2f}, right {side:+.2f}'
    print('REPORT', label)
    for n in ('thigh_l', 'calf_l', 'thigh_r', 'calf_r', 'upperarm_l', 'lowerarm_l', 'upperarm_r', 'lowerarm_r'):
        print('  ', ang(n))


def skin_check(P, label):
    body = bpy.data.objects['Harry_Body']
    masks = [m for m in body.modifiers if m.type == 'MASK']
    for m in masks:
        m.show_viewport = False
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(dg)
    me = ev.to_mesh()
    vg = {g.name: g.index for g in body.vertex_groups}
    print('SKIN', label, 'mods', [m.type for m in body.modifiers], 'parent', body.parent.name if body.parent else None)
    for name in ('foot_l', 'calf_l', 'hand_l', 'lowerarm_l', 'head'):
        if name not in vg:
            print('  no group', name)
            continue
        idx = vg[name]
        pts = []
        for v in body.data.vertices:
            for g in v.groups:
                if g.group == idx and g.weight > 0.6:
                    pts.append(ev.matrix_world @ me.vertices[v.index].co)
        if not pts:
            print('  empty group', name)
            continue
        c = sum(pts, Vector()) / len(pts)
        h = Vector(P.pb[name].head)
        mid = P.rig.matrix_world @ ((Vector(P.pb[name].head) + Vector(P.pb[name].tail)) / 2)
        print(f'   {name}: n={len(pts)} mesh centre {tuple(round(x,2) for x in c)} bone mid {tuple(round(x,2) for x in mid)} dist {(c-mid).length:.2f}')
    ev.to_mesh_clear()
    for m in masks:
        m.show_viewport = True

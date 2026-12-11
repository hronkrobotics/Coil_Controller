"""Cycles renders of the Coil Controller from out/mesh/*.npz.

usage: python3 render_blender.py VIEW [VIEW ...] [--samples N] [--scale S]
Writes out/renders/<view>.png (RGBA) and composites onto the CNC_Controller still background.
"""
import json, math, os, sys, time
import numpy as np
import bpy
from mathutils import Vector

T0 = time.time()
MESH = "out/mesh"
OUT = "out/renders"
os.makedirs(OUT, exist_ok=True)
MATS = json.load(open(f"{MESH}/materials.json"))
MM = 0.001
BG = (214, 211, 204)                       # CNC_Controller CAD-still background

args = [a for a in sys.argv[1:]]
SAMPLES = int(args[args.index("--samples") + 1]) if "--samples" in args else 96
SCALE = float(args[args.index("--scale") + 1]) if "--scale" in args else 1.0
VIEWS_REQ = [a for a in args if not a.startswith("--") and not a.replace(".", "").isdigit()]


def log(*a):
    print(f"[{time.time() - T0:6.1f}s]", *a, flush=True)


# ------------------------------------------------------------------ materials
def principled(name, base, metallic=0.0, rough=0.5, spec=0.5, coat=0.0, sss=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    for key in ("Specular IOR Level", "Specular"):
        if key in b.inputs:
            b.inputs[key].default_value = spec
            break
    if coat and "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = 0.08
    if sss and "Subsurface Weight" in b.inputs:
        b.inputs["Subsurface Weight"].default_value = sss
        b.inputs["Subsurface Radius"].default_value = (0.002, 0.002, 0.002)
    return m


def lin(c):                                     # sRGB 0-255 -> linear
    c = np.array(c) / 255.0
    return tuple(np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4))


MAT = {
    "alu": principled("alu", lin((200, 202, 205)), metallic=1.0, rough=0.30),
    "petg": principled("petg", lin((218, 218, 213)), rough=0.42, spec=0.45, sss=0.05),
    "brass": principled("brass", lin((176, 128, 52)), metallic=1.0, rough=0.32),
    "pcb_green": principled("pcb_green", lin((22, 92, 46)), rough=0.38, coat=0.2),
    "pcb_red": principled("pcb_red", lin((118, 20, 18)), rough=0.42, coat=0.15),
    "pcb_black": principled("pcb_black", lin((20, 20, 22)), rough=0.30, coat=0.4),
    "black": principled("black", lin((24, 24, 26)), rough=0.45),
    "gold": principled("gold", lin((230, 186, 98)), metallic=1.0, rough=0.22),
    "nickel": principled("nickel", lin((196, 198, 202)), metallic=1.0, rough=0.24),
    "red_plastic": principled("red_plastic", lin((190, 24, 24)), rough=0.35, coat=0.3),
    "alu_dark": principled("alu_dark", lin((120, 122, 128)), metallic=1.0, rough=0.35),
    "white_plastic": principled("white_plastic", lin((235, 235, 230)), rough=0.5),
    "tray": principled("tray", lin((236, 140, 46)), rough=0.5),
    "clamp": principled("clamp", lin((58, 140, 190)), rough=0.5),
}


# ------------------------------------------------------------------ scene
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    global MAT
    MAT = {k: principled(k, *v) for k, v in MAT_SPECS.items()}


MAT_SPECS = {}  # filled lazily below (keeps factory reset simple)


def load_part(name, offset=(0, 0, 0)):
    d = np.load(f"{MESH}/{name}.npz")
    V = d["V"].astype(np.float64)
    V = (V + np.array(offset)) * MM
    F, M, N = d["F"], d["M"], d["N"]
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel())
    me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3))
    me.polygons.foreach_set("loop_total", np.full(len(F), 3))
    used = sorted(set(M.tolist()))
    for mi in used:
        me.materials.append(MAT[MATS[mi]])
    remap = {mi: i for i, mi in enumerate(used)}
    me.polygons.foreach_set("material_index", np.array([remap[m] for m in M.tolist()], dtype=np.int32))
    me.update(calc_edges=True)
    if len(N):
        me.polygons.foreach_set("use_smooth", np.ones(len(F), dtype=bool))
        me.normals_split_custom_set_from_vertices([tuple(n) for n in N.tolist()])
    me.validate(clean_customdata=False)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob, V


def setup_world(scene):
    w = bpy.data.worlds.new("w"); scene.world = w
    w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    grad = nt.nodes.new("ShaderNodeTexGradient"); grad.gradient_type = "LINEAR"
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, -math.pi / 2, 0)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.45; ramp.color_ramp.elements[0].color = (0.30, 0.30, 0.31, 1)
    ramp.color_ramp.elements[1].position = 0.75; ramp.color_ramp.elements[1].color = (0.95, 0.95, 0.96, 1)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], grad.inputs["Vector"])
    nt.links.new(grad.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.30
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def area_light(name, loc, target, size, energy, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, "AREA"); ld.size = size; ld.energy = energy; ld.color = color
    ob = bpy.data.objects.new(name, ld); bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


def shadow_catcher(z):
    me = bpy.data.meshes.new("floor")
    s = 3.0
    me.from_pydata([(-s, -s, z), (s, -s, z), (s, s, z), (-s, s, z)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new("floor", me); bpy.context.scene.collection.objects.link(ob)
    ob.is_shadow_catcher = True
    return ob


def camera(scene, target, az, el, lens, pts, margin=1.06, res=(1400, 973), shift=(0, 0)):
    cd = bpy.data.cameras.new("cam"); cd.lens = lens; cd.sensor_width = 36
    cd.shift_x, cd.shift_y = shift
    cam = bpy.data.objects.new("cam", cd); scene.collection.objects.link(cam); scene.camera = cam
    d = Vector((math.cos(math.radians(el)) * math.cos(math.radians(az)),
                math.cos(math.radians(el)) * math.sin(math.radians(az)),
                math.sin(math.radians(el))))
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    scene.render.resolution_x, scene.render.resolution_y = int(res[0] * SCALE), int(res[1] * SCALE)
    dg = bpy.context.evaluated_depsgraph_get()
    coords = [c for p in pts for c in p]
    loc, _ = cam.camera_fit_coords(dg, coords)
    loc = Vector(loc)
    # pull back about the fitted position along the view direction for a margin
    cen = Vector(np.mean(np.array(pts), axis=0))
    cam.location = loc + d * ((loc - cen).length * (margin - 1.0))
    return cam


def bbox_pts(objs_V):
    allv = np.vstack(objs_V)
    lo, hi = allv.min(0), allv.max(0)
    return [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], lo, hi


def render_view(name, cfg):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    global MAT
    MAT = {k: v for k, v in build_mats().items()}
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = SAMPLES
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 2
    scene.cycles.sample_clamp_indirect = 6.0
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    setup_world(scene)
    Vs = []
    fit = []
    for part in cfg["parts"]:
        pname, off = (part, (0, 0, 0)) if isinstance(part, str) else part
        ob, V = load_part(pname, off)
        Vs.append(V)
        if not cfg.get("fit") or any(pname.startswith(f) for f in cfg["fit"]):
            fit.append(V)
    pts, lo, hi = bbox_pts(fit)
    cen = (lo + hi) / 2
    shadow_catcher(-5.0 * MM)
    span = max(hi - lo)
    # studio lights relative to the scene centre
    c = Vector(cen)
    area_light("key", c + Vector((-0.55, -0.75, 0.95)) * max(span / 0.35, 0.6), c, 0.9, 85 * max(span / 0.35, 0.6) ** 2)
    area_light("fill", c + Vector((0.85, -0.25, 0.45)) * max(span / 0.35, 0.6), c, 1.2, 35 * max(span / 0.35, 0.6) ** 2)
    area_light("top", c + Vector((0.1, 0.35, 1.1)) * max(span / 0.35, 0.6), c, 1.5, 45 * max(span / 0.35, 0.6) ** 2)
    camera(scene, cen, cfg["az"], cfg["el"], cfg.get("lens", 50), pts, cfg.get("margin", 1.06), cfg.get("res", (1400, 973)))
    fn = f"{OUT}/{name}_rgba.png"
    scene.render.filepath = fn
    t = time.time()
    bpy.ops.render.render(write_still=True)
    log(name, "rendered in", round(time.time() - t, 1), "s")
    composite(fn, f"{OUT}/{name}.png")


def composite(src, dst):
    from PIL import Image
    im = Image.open(src).convert("RGBA")
    bg = Image.new("RGBA", im.size, BG + (255,))
    bg.alpha_composite(im)
    bg.convert("RGB").save(dst, optimize=True)
    log("wrote", dst)


def build_mats():
    return {
        "alu": principled("alu", lin((200, 202, 205)), metallic=1.0, rough=0.30),
        "petg": principled("petg", lin((218, 218, 213)), rough=0.42, spec=0.45, sss=0.05),
        "brass": principled("brass", lin((176, 128, 52)), metallic=1.0, rough=0.32),
        "pcb_green": principled("pcb_green", lin((22, 92, 46)), rough=0.38, coat=0.2),
        "pcb_red": principled("pcb_red", lin((118, 20, 18)), rough=0.42, coat=0.15),
        "pcb_black": principled("pcb_black", lin((20, 20, 22)), rough=0.30, coat=0.4),
        "black": principled("black", lin((24, 24, 26)), rough=0.45),
        "gold": principled("gold", lin((230, 186, 98)), metallic=1.0, rough=0.22),
        "nickel": principled("nickel", lin((196, 198, 202)), metallic=1.0, rough=0.24),
        "red_plastic": principled("red_plastic", lin((190, 24, 24)), rough=0.35, coat=0.3),
        "alu_dark": principled("alu_dark", lin((120, 122, 128)), metallic=1.0, rough=0.35),
        "white_plastic": principled("white_plastic", lin((235, 235, 230)), rough=0.5),
        "tray": principled("tray", lin((236, 140, 46)), rough=0.5),
        "clamp": principled("clamp", lin((58, 140, 190)), rough=0.5),
    }


# ------------------------------------------------------------------ parts and views
STANDOFFS = sorted(f[:-4] for f in os.listdir(MESH) if f.startswith("Standoff_"))
S_GRILL = [s for s in STANDOFFS if "_Grill_" in s]
S_BOARDS = [s for s in STANDOFFS if "_ProtoFull_" in s or "_RaspberryPi_" in s]
S_STACK = [s for s in STANDOFFS if "_MDD10A_stack_" in s]
PLATE = ["Base_Plate"]
BOARDS = ["Proto-Full", "Raspberry_Pi_5"]
STACK = ["Driver_End_Bracket_A", "Driver_End_Bracket_B"] + [f"MDD10A_{i}" for i in range(1, 9)]
PANEL = ["GX16_Bracket", "GX16-8P_1", "GX16-8P_2", "GX16-8P_3", "GX16-8P_4", "Banana_red", "Banana_black"]
GRILL = ["Grill_Frame_West", "Grill_Frame_East", "Grill_Lattice_West", "Grill_Lattice_East"]
BASE_ALL = PLATE + S_GRILL + S_BOARDS + BOARDS + STACK + S_STACK + PANEL


def lifted(parts, dz):
    return [(p, (0, 0, dz)) for p in parts]


VIEWS = {
    "hero": dict(parts=BASE_ALL + GRILL, az=-38, el=27, lens=50, res=(1800, 1240), margin=1.04),
    "01-plate": dict(parts=PLATE, az=-58, el=34, lens=50, margin=1.05),
    "02-boards": dict(parts=PLATE + S_GRILL + S_BOARDS + BOARDS, az=-58, el=34, lens=50, margin=1.05),
    "03-driver-stack": dict(parts=PLATE + S_GRILL + S_BOARDS + BOARDS + STACK + S_STACK, az=-150, el=30, lens=50,
                            fit=["Driver_End", "MDD10A", "Standoff_MDD10A"], margin=1.12),
    "04-panel": dict(parts=BASE_ALL, az=25, el=24, lens=50, fit=["GX16", "Banana", "Raspberry"], margin=1.1),
    "05-grill-exploded": dict(parts=BASE_ALL + lifted(GRILL, 55), az=-38, el=27, lens=50, margin=1.04),
    "06-installed-rear": dict(parts=BASE_ALL + GRILL, az=135, el=27, lens=50, margin=1.04),
}

if __name__ == "__main__":
    for v in VIEWS_REQ:
        render_view(v, VIEWS[v])

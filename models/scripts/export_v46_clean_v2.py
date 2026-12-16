"""S35 wrapper v2: bake procedural Base Color AND Roughness by evaluating the node graph
at neutral driver values (OBJECT_INFO.Random=0.5, TEX_NOISE.Fac=0.5, Generated Z=0.5,
COLOR_RAMP evaluated at the incoming Fac), then run export_v43_glb.py.

Why v2: the S31..S33 wrapper used `material.diffuse_color` (the viewport colour) as the
baseColorFactor. For 上料机 / 视觉检测 / some S* materials the real shader colour comes
from MIX / RGB / ColorRamp nodes and is very different from diffuse_color
(e.g. 上料机 · mat_0.002: diffuse [0.216, 0.216, 1.0] vs shader ~[0.014, 0.047, 0.185];
视觉检测 · mat_25: diffuse [1, 0, 1] vs shader ~[0.013, 0.013, 0.014]).
Roughness was linked to noise/ramp in all those materials, so the exporter wrote no
roughnessFactor (glTF default 1.0) although the shader is ~0.2..0.4.

Usage:
  blender.exe -b <v46.blend> --python export_v46_clean_v2.py -- <out.glb>
"""
import bpy
import os
import sys
import runpy

os.environ.setdefault("V43_STRIP_HALL", "1")
os.environ.setdefault("V43_INCLUDE_HIDDEN", "0")

EV_TEX_AS_WHITE = False   # when True the evaluator returns white for TEX_IMAGE nodes
TEX_FACTORS = {}          # material name -> (r, g, b) multiplier baked for textured materials
TEX_CHAIN_ALLOWED = {"TEX_IMAGE", "TEX_COORD", "MAPPING", "TEX_NOISE", "VALTORGB", "MIX", "MIX_RGB", "MAP_RANGE", "RGB", "SEPXYZ", "MATH"}


def collect_upstream(sock, seen):
    for l in sock.links:
        n = l.from_node
        if n.name in seen:
            continue
        seen.add(n.name)
        for s in n.inputs:
            collect_upstream(s, seen)
    return seen


def has_image_upstream(sock, seen=None):
    if seen is None:
        seen = set()
    for link in sock.links:
        node = link.from_node
        if node.name in seen:
            continue
        seen.add(node.name)
        if node.type == "TEX_IMAGE":
            return True
        for sub in node.inputs:
            if has_image_upstream(sub, seen):
                return True
    return False


def _fnum(node, name):
    for s in node.inputs:
        if s.name == name and s.enabled and s.type in ("VALUE", "INT"):
            return float(s.default_value)
    return None


def _ident(node, ident):
    for s in node.inputs:
        if s.identifier == ident:
            return s
    return None


def _as_vec(v):
    return (v, v, v) if isinstance(v, float) else v


def _ramp(node, fac):
    els = sorted(node.color_ramp.elements, key=lambda e: e.position)
    if fac <= els[0].position:
        c = els[0].color
        return (c[0], c[1], c[2])
    if fac >= els[-1].position:
        c = els[-1].color
        return (c[0], c[1], c[2])
    for i in range(len(els) - 1):
        a, b = els[i], els[i + 1]
        if a.position <= fac <= b.position:
            t = (fac - a.position) / max(b.position - a.position, 1e-9)
            ca, cb = a.color, b.color
            return (ca[0] + (cb[0] - ca[0]) * t, ca[1] + (cb[1] - ca[1]) * t, ca[2] + (cb[2] - ca[2]) * t)
    return (0.5, 0.5, 0.5)


def _blend(bt, x, y, f):
    if bt == "MIX":
        return x + (y - x) * f
    if bt == "MULTIPLY":
        return x + (x * y - x) * f
    if bt == "ADD":
        return x + y * f
    if bt == "SCREEN":
        s = 1 - (1 - x) * (1 - y)
        return x + (s - x) * f
    if bt == "DARKEN":
        return x + (min(x, y) - x) * f
    if bt == "LIGHTEN":
        return x + (max(x, y) - x) * f
    if bt == "SUBTRACT":
        return x + ((x - y) - x) * f
    return x


def ev(sock, depth=0):
    """Evaluate a socket at neutral drivers. Returns float, (r,g,b) or None (unsupported)."""
    if depth > 16:
        return None
    if not sock.is_linked:
        v = sock.default_value
        try:
            if hasattr(v, "__len__"):
                return (float(v[0]), float(v[1]), float(v[2]))
            return float(v)
        except Exception:
            return None
    n = sock.links[0].from_node
    t = n.type
    if t == "TEX_IMAGE":
        return (1.0, 1.0, 1.0) if EV_TEX_AS_WHITE else None
    if t == "OBJECT_INFO":
        return 0.5
    if t in ("TEX_NOISE", "TEX_WAVE"):
        return 0.5
    if t == "TEX_COORD":
        return (0.5, 0.5, 0.5)
    if t == "RGB":
        c = n.outputs[0].default_value
        return (float(c[0]), float(c[1]), float(c[2]))
    if t == "SEPXYZ":
        v = ev(n.inputs[0], depth + 1)
        if v is None or isinstance(v, float):
            return 0.5
        return v[2]
    if t == "VALTORGB":
        f = ev(n.inputs[0], depth + 1)
        if f is None:
            f = 0.5
        if not isinstance(f, float):
            f = f[0]
        return _ramp(n, f)
    if t == "MAP_RANGE":
        v = ev(n.inputs[0], depth + 1)
        if v is None:
            return None
        if not isinstance(v, float):
            v = v[0]
        a, b, c, d = _fnum(n, "From Min"), _fnum(n, "From Max"), _fnum(n, "To Min"), _fnum(n, "To Max")
        if None in (a, b, c, d) or b == a:
            return None
        x = (v - a) / (b - a)
        if getattr(n, "clamp", True):
            x = max(0.0, min(1.0, x))
        return c + x * (d - c)
    if t == "MIX_RGB":
        fac = ev(n.inputs[0], depth + 1)
        c1 = ev(n.inputs[1], depth + 1)
        c2 = ev(n.inputs[2], depth + 1)
        if fac is None or c1 is None or c2 is None:
            return None
        f = fac if isinstance(fac, float) else fac[0]
        c1 = _as_vec(c1)
        c2 = _as_vec(c2)
        return tuple(_blend(n.blend_type, c1[i], c2[i], f) for i in range(3))
    if t == "MIX":
        if getattr(n, "data_type", "") != "RGBA":
            return None
        fs = _ident(n, "Factor_Float")
        a = _ident(n, "A_Color")
        b = _ident(n, "B_Color")
        if fs is None or a is None or b is None:
            return None
        fac = ev(fs, depth + 1)
        c1 = ev(a, depth + 1)
        c2 = ev(b, depth + 1)
        if fac is None or c1 is None or c2 is None:
            return None
        f = fac if isinstance(fac, float) else fac[0]
        c1 = _as_vec(c1)
        c2 = _as_vec(c2)
        bt = getattr(n, "blend_type", "MIX")
        return tuple(_blend(bt, c1[i], c2[i], f) for i in range(3))
    if t == "MATH":
        a = ev(n.inputs[0], depth + 1)
        b = ev(n.inputs[1], depth + 1) if len(n.inputs) > 1 else 0.0
        if not isinstance(a, float) or not isinstance(b, float):
            return None
        op = n.operation
        if op == "MULTIPLY":
            return a * b
        if op == "ADD":
            return a + b
        if op == "SUBTRACT":
            return a - b
        if op == "DIVIDE":
            return a / b if b else 0.0
        return None
    return None


def bake_procedural():
    global EV_TEX_AS_WHITE
    n_base = 0
    n_rough = 0
    n_texmult = 0
    failed = []
    skipped_tex = []
    for m in bpy.data.materials:
        if not m.use_nodes or not m.node_tree:
            continue
        nt = m.node_tree
        for nd in nt.nodes:
            if nd.type != "BSDF_PRINCIPLED":
                continue
            bc = nd.inputs.get("Base Color")
            if bc is None or not bc.is_linked:
                continue
            if has_image_upstream(bc):
                # textured: approximate the procedural multiply chain (image * noise/ramp) by a
                # constant baseColorFactor so glTF can express it (texture * factor)
                seen = collect_upstream(bc, set())
                types = {nt.nodes[nm].type for nm in seen}
                tex_nodes = [nt.nodes[nm] for nm in seen if nt.nodes[nm].type == "TEX_IMAGE"]
                if types <= TEX_CHAIN_ALLOWED and len(tex_nodes) == 1 and tex_nodes[0].image is not None:
                    EV_TEX_AS_WHITE = True
                    mult = ev(bc)
                    EV_TEX_AS_WHITE = False
                    if isinstance(mult, tuple) and all(0.2 <= c <= 1.05 for c in mult) and any(c < 0.99 for c in mult):
                        tex = tex_nodes[0]
                        mix = nt.nodes.new("ShaderNodeMixRGB")
                        mix.name = "S35_TEXFACTOR"
                        mix.blend_type = "MULTIPLY"
                        mix.inputs[0].default_value = 1.0
                        nt.links.new(tex.outputs["Color"], mix.inputs[1])
                        mix.inputs[2].default_value = (mult[0], mult[1], mult[2], 1.0)
                        nt.links.new(mix.outputs[0], bc)
                        TEX_FACTORS[m.name] = (float(mult[0]), float(mult[1]), float(mult[2]))
                        n_texmult += 1
                else:
                    skipped_tex.append(m.name)
            else:
                col = ev(bc)
                if col is None or isinstance(col, float):
                    failed.append(m.name)
                else:
                    bc.default_value = (max(0.0, col[0]), max(0.0, col[1]), max(0.0, col[2]), 1.0)
                    for link in list(bc.links):
                        nt.links.remove(link)
                    n_base += 1
            # roughness: only when it can be evaluated WITHOUT any image texture upstream
            r = nd.inputs.get("Roughness")
            if r is not None and r.is_linked and not has_image_upstream(r):
                rv = ev(r)
                if isinstance(rv, tuple):
                    rv = rv[0]
                if isinstance(rv, float):
                    r.default_value = max(0.0, min(1.0, rv))
                    for link in list(r.links):
                        nt.links.remove(link)
                    n_rough += 1
    print("[s35] base colors baked:", n_base, "| tex-factor baked:", n_texmult, "| roughness baked:", n_rough, "| failed:", len(failed), "| tex skipped:", len(skipped_tex))
    if failed:
        print("[s35] unbaked:", failed[:20])
    if skipped_tex:
        print("[s35] tex skipped:", skipped_tex[:20])
    return n_base, n_rough, failed


def patch_glb_basecolor(path, factors):
    """The Blender exporter ignores the MixRGB(texture * constant) factor, so write
    pbrMetallicRoughness.baseColorFactor into the GLB JSON chunk ourselves."""
    import struct
    import json as _json
    if not factors or not os.path.exists(path):
        return 0
    with open(path, 'rb') as fh:
        data = fh.read()
    if data[:4] != b'glTF':
        print('[s35] patch: not a GLB', path)
        return 0
    jlen, jtype = struct.unpack_from('<II', data, 12)
    jstart = 20
    jend = jstart + jlen
    j = _json.loads(data[jstart:jend].decode('utf-8'))
    n = 0
    for m in j.get('materials', []):
        nm = m.get('name')
        if nm in factors:
            pm = m.setdefault('pbrMetallicRoughness', {})
            r, g, b = factors[nm]
            pm['baseColorFactor'] = [float(r), float(g), float(b), 1.0]
            n += 1
    if n == 0:
        return 0
    js = _json.dumps(j, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    js += b' ' * ((4 - len(js) % 4) % 4)
    rest = data[jend:]
    total = 12 + 8 + len(js) + len(rest)
    out = b'glTF' + struct.pack('<II', 2, total) + struct.pack('<II', len(js), 0x4E4F534A) + js + rest
    with open(path, 'wb') as fh:
        fh.write(out)
    print('[s35] baseColorFactor patched on', n, 'materials ->', factors)
    return n


bake_procedural()
script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "export_v43_glb.py")
runpy.run_path(script, run_name="__main__")

if '--' in sys.argv and len(sys.argv) > sys.argv.index('--') + 1:
    _out = sys.argv[sys.argv.index('--') + 1]
    patch_glb_basecolor(_out, TEX_FACTORS)

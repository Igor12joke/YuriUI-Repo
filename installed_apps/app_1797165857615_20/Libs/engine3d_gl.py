"""Native PyQt6 OpenGL 3D Engine (GLSL Shaders + VBO + 6DoF Camera + SpotLight).
Zero external dependencies beyond PyQt6.
"""

from __future__ import annotations

import math
import struct

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QMatrix4x4, QVector3D
from PyQt6.QtOpenGL import QOpenGLBuffer, QOpenGLShader, QOpenGLShaderProgram
from PyQt6.QtOpenGLWidgets import QOpenGLWidget

GL_TRIANGLES = 0x0004
GL_FLOAT = 0x1406
GL_DEPTH_TEST = 0x0B71
GL_CULL_FACE = 0x0B44
GL_COLOR_BUFFER_BIT = 0x4000
GL_DEPTH_BUFFER_BIT = 0x0100

VERTEX_SHADER_SRC = """#version 120
attribute vec3 a_pos;
attribute vec3 a_norm;
attribute vec3 a_col;

uniform mat4 u_mvp;
uniform mat4 u_model;

varying vec3 v_world_pos;
varying vec3 v_world_norm;
varying vec3 v_col;

void main() {
    vec4 wp = u_model * vec4(a_pos, 1.0);
    v_world_pos = wp.xyz;
    v_world_norm = normalize(mat3(u_model) * a_norm);
    v_col = a_col;
    gl_Position = u_mvp * vec4(a_pos, 1.0);
}
"""

FRAGMENT_SHADER_SRC = """#version 120
varying vec3 v_world_pos;
varying vec3 v_world_norm;
varying vec3 v_col;

uniform vec3 u_cam_pos;
uniform vec3 u_cam_dir;
uniform float u_flash_on;
uniform float u_lights_on;
uniform vec3 u_fog_col;
uniform float u_danger;

void main() {
    vec3 N = normalize(v_world_norm);
    vec3 to_frag = v_world_pos - u_cam_pos;
    float dist = length(to_frag);
    vec3 L_cam = normalize(-to_frag);

    // Base school ambient + ceiling directional light
    vec3 sun_dir = normalize(vec3(0.25, 0.92, 0.30));
    float diff_ceil = max(dot(N, sun_dir), 0.0) * 0.45;
    float ambient = mix(0.06, 0.42, u_lights_on) + diff_ceil * mix(0.12, 1.0, u_lights_on);

    // Dynamic Flashlight SpotLight
    float spot = 0.0;
    if (u_flash_on > 0.5) {
        float cos_theta = dot(normalize(to_frag), normalize(u_cam_dir));
        float cone = smoothstep(0.76, 0.97, cos_theta);
        float atten = 1.0 / (1.0 + 0.09 * dist + 0.032 * dist * dist);
        float ndotl = max(dot(N, L_cam), 0.15);
        spot = cone * atten * ndotl * 2.15;
    }

    vec3 lit = v_col * (ambient + spot);
    if (u_danger > 0.01) {
        lit = mix(lit, lit * vec3(1.25, 0.65, 0.72), u_danger * 0.65);
    }

    // Exponential atmospheric 3D fog
    float fog_dens = mix(0.13, 0.045, u_lights_on);
    float fog_f = 1.0 - exp(-pow(dist * fog_dens, 1.4));
    fog_f = clamp(fog_f, 0.0, 0.96);

    vec3 final_col = mix(lit, u_fog_col, fog_f);
    gl_FragColor = vec4(final_col, 1.0);
}
"""


class MeshBuilder:
    """Builds interleaved float32 vertex buffers: (x, y, z, nx, ny, nz, r, g, b)."""

    def __init__(self):
        self._data: list[float] = []
        self.vertex_count = 0

    def add_quad(self, p0, p1, p2, p3, normal, color):
        nx, ny, nz = normal
        r, g, b = color
        for p in (p0, p1, p2, p0, p2, p3):
            self._data.extend((p[0], p[1], p[2], nx, ny, nz, r, g, b))
        self.vertex_count += 6

    def add_box(self, cx: float, cy: float, cz: float, sx: float, sy: float, sz: float, color: tuple[float, float, float]):
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        x0, x1 = cx - hx, cx + hx
        y0, y1 = cy - hy, cy + hy
        z0, z1 = cz - hz, cz + hz
        # Front (+Z)
        self.add_quad((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), (0.0, 0.0, 1.0), color)
        # Back (-Z)
        self.add_quad((x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (0.0, 0.0, -1.0), color)
        # Left (-X)
        self.add_quad((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0), (-1.0, 0.0, 0.0), color)
        # Right (+X)
        self.add_quad((x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (1.0, 0.0, 0.0), color)
        # Top (+Y)
        self.add_quad((x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0), (0.0, 1.0, 0.0), color)
        # Bottom (-Y)
        self.add_quad((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), (0.0, -1.0, 0.0), color)

    def to_bytes(self) -> bytes:
        if not self._data:
            return b""
        return struct.pack(f"<{len(self._data)}f", *self._data)


def build_school_mesh(grid: list[list[int]]) -> tuple[bytes, int]:
    """Builds full 3D school geometry (floor, ceiling, walls, trim, doors, desks, lockers)."""
    mb = MeshBuilder()
    mh = len(grid)
    mw = len(grid[0])
    wall_h = 2.6

    # Floor & Ceiling tiles
    for gz in range(mh):
        for gx in range(mw):
            cx, cz = gx + 0.5, gz + 0.5
            checker = ((gx + gz) & 1) == 0
            fcol = (0.20, 0.22, 0.28) if checker else (0.16, 0.18, 0.24)
            mb.add_quad((gx, 0.0, gz + 1), (gx + 1, 0.0, gz + 1), (gx + 1, 0.0, gz), (gx, 0.0, gz), (0.0, 1.0, 0.0), fcol)
            ccol = (0.28, 0.30, 0.36) if checker else (0.25, 0.27, 0.33)
            mb.add_quad((gx, wall_h, gz), (gx + 1, wall_h, gz), (gx + 1, wall_h, gz + 1), (gx, wall_h, gz + 1), (0.0, -1.0, 0.0), ccol)

            t = grid[gz][gx]
            if t == 1:
                # Upper plaster + lower wainscoting
                mb.add_box(cx, 1.85, cz, 1.0, 1.5, 1.0, (0.68, 0.71, 0.76))
                mb.add_box(cx, 0.55, cz, 1.01, 1.1, 1.01, (0.42, 0.48, 0.56))
            elif t == 2:
                # Open classroom doorway frame (top header + side pillars)
                mb.add_box(cx, 2.30, cz, 1.0, 0.60, 0.35, (0.50, 0.33, 0.22))
                mb.add_box(gx + 0.12, 1.0, cz, 0.24, 2.0, 0.35, (0.42, 0.26, 0.18))
                mb.add_box(gx + 0.88, 1.0, cz, 0.24, 2.0, 0.35, (0.42, 0.26, 0.18))
            elif t == 3:
                # Locked Exit Door with glowing EXIT sign
                mb.add_box(cx, 1.30, cz, 1.0, 2.6, 0.45, (0.22, 0.28, 0.36))
                mb.add_box(cx, 2.18, cz + 0.25, 0.56, 0.20, 0.06, (0.15, 0.92, 0.72))
                mb.add_box(cx + 0.32, 1.12, cz + 0.24, 0.14, 0.24, 0.06, (0.95, 0.24, 0.38))

    # 3D Classroom desks (placed in non-blocking corners of rooms)
    desk_spots = [
        (1.6, 1.6), (3.4, 1.6),
        (13.6, 1.6), (15.6, 1.6),
        (1.6, 8.6), (3.4, 8.6),
        (13.6, 8.6), (15.6, 8.6),
        (1.6, 15.6), (15.6, 15.6),
    ]
    for dx, dz in desk_spots:
        mb.add_box(dx, 0.62, dz, 0.72, 0.06, 0.48, (0.64, 0.45, 0.28))
        mb.add_box(dx - 0.30, 0.30, dz - 0.18, 0.06, 0.60, 0.06, (0.30, 0.34, 0.40))
        mb.add_box(dx + 0.30, 0.30, dz - 0.18, 0.06, 0.60, 0.06, (0.30, 0.34, 0.40))
        mb.add_box(dx - 0.30, 0.30, dz + 0.18, 0.06, 0.60, 0.06, (0.30, 0.34, 0.40))
        mb.add_box(dx + 0.30, 0.30, dz + 0.18, 0.06, 0.60, 0.06, (0.30, 0.34, 0.40))

    return mb.to_bytes(), mb.vertex_count


def build_saiko_mesh(state: str, anim_phase: float) -> tuple[bytes, int]:
    """Builds articulated 3D Saiko character mesh."""
    mb = MeshBuilder()
    skin = (0.98, 0.86, 0.82)
    hair = (0.12, 0.18, 0.42)
    uniform = (0.94, 0.96, 0.99)
    skirt = (0.16, 0.22, 0.42)
    ribbon = (0.88, 0.16, 0.30)
    eye_col = (1.0, 0.14, 0.28) if state == "YANDERE" else ((0.55, 0.60, 0.70) if state == "STUNNED" else (0.25, 0.55, 0.96))

    swing = math.sin(anim_phase * 7.0) * 0.12 if state != "STUNNED" else 0.0
    # Legs
    mb.add_box(-0.10, 0.32, swing, 0.12, 0.64, 0.12, skin)
    mb.add_box(0.10, 0.32, -swing, 0.12, 0.64, 0.12, skin)
    # Skirt
    mb.add_box(0.0, 0.72, 0.0, 0.42, 0.28, 0.28, skirt)
    # Sailor torso + collar + ribbon
    mb.add_box(0.0, 1.08, 0.0, 0.38, 0.46, 0.24, uniform)
    mb.add_box(0.0, 1.24, 0.02, 0.40, 0.12, 0.26, skirt)
    mb.add_box(0.0, 1.12, 0.13, 0.14, 0.10, 0.04, ribbon)
    # Head + twin-tails
    head_tilt = -0.10 if state == "STUNNED" else 0.0
    mb.add_box(0.0, 1.50 + head_tilt, 0.0, 0.32, 0.32, 0.30, skin)
    mb.add_box(0.0, 1.63 + head_tilt, -0.02, 0.35, 0.12, 0.33, hair)
    mb.add_box(-0.22, 1.32 + head_tilt, -0.06, 0.12, 0.54, 0.14, hair)
    mb.add_box(0.22, 1.32 + head_tilt, -0.06, 0.12, 0.54, 0.14, hair)
    # Glowing eyes
    mb.add_box(-0.07, 1.50 + head_tilt, 0.155, 0.06, 0.05, 0.02, eye_col)
    mb.add_box(0.07, 1.50 + head_tilt, 0.155, 0.06, 0.05, 0.02, eye_col)
    # Arms + scissors in Yandere state
    arm_y = 1.18 if state == "YANDERE" else 1.02
    arm_z = 0.22 if state == "YANDERE" else 0.04
    mb.add_box(-0.26, 1.02, -swing * 0.6, 0.11, 0.42, 0.11, uniform)
    mb.add_box(0.26, arm_y, arm_z, 0.11, 0.42, 0.11, uniform)
    if state == "YANDERE":
        mb.add_box(0.28, 1.34, 0.42, 0.04, 0.06, 0.42, (0.88, 0.92, 0.98))

    return mb.to_bytes(), mb.vertex_count


def build_items_mesh(items: list[dict], spin_t: float) -> tuple[bytes, int]:
    """Builds floating rotating 3D pickup cubes for uncollected items."""
    mb = MeshBuilder()
    palette = {
        "note": (0.98, 0.88, 0.40),
        "key": (0.22, 0.89, 0.78),
        "battery": (0.38, 0.65, 0.98),
        "medkit": (0.96, 0.24, 0.38),
        "switch": (0.98, 0.75, 0.15),
    }
    for idx, it in enumerate(items):
        if it.get("taken"):
            continue
        bob = 0.55 + math.sin(spin_t * 3.0 + idx) * 0.10
        col = palette.get(it["kind"], (1.0, 1.0, 1.0))
        sz = 0.26 if it["kind"] != "switch" else 0.20
        mb.add_box(it["x"], bob, it["y"], sz, sz, sz, col)
    return mb.to_bytes(), mb.vertex_count



class _GLProxy:
    """Resolves core OpenGL functions safely across any PyQt6 version."""

    def __init__(self, ctx):
        import ctypes
        self._ok = False
        try:
            from PyQt6.QtOpenGL import QOpenGLVersionFunctionsFactory, QOpenGLVersionProfile
            prof = QOpenGLVersionProfile()
            prof.setVersion(2, 1)
            fn = QOpenGLVersionFunctionsFactory.get(prof, ctx)
            if fn is not None:
                fn.initializeOpenGLFunctions()
                self.glEnable = fn.glEnable
                self.glViewport = fn.glViewport
                self.glClearColor = fn.glClearColor
                self.glClear = fn.glClear
                self.glDrawArrays = fn.glDrawArrays
                self._ok = True
                return
        except Exception:
            pass

        def _proc(name: bytes, restype, *argtypes):
            addr = ctx.getProcAddress(name)
            ptr = int(addr)
            if not ptr:
                raise RuntimeError(f"OpenGL symbol not found: {name!r}")
            return ctypes.CFUNCTYPE(restype, *argtypes)(ptr)

        self.glEnable = _proc(b"glEnable", None, ctypes.c_uint)
        self.glViewport = _proc(b"glViewport", None, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int)
        self.glClearColor = _proc(b"glClearColor", None, ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float)
        self.glClear = _proc(b"glClear", None, ctypes.c_uint)
        self.glDrawArrays = _proc(b"glDrawArrays", None, ctypes.c_uint, ctypes.c_int, ctypes.c_int)
        self._ok = True


class GL3DViewport(QOpenGLWidget):
    def __init__(self, app_owner, grid: list[list[int]]):
        super().__init__(app_owner)
        self.owner = app_owner
        self.grid = grid
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._gl = None
        self._prog = None
        self._static_vbo = None
        self._static_verts = 0
        self._dyn_vbo = None
        self._drag_last = None

    def initializeGL(self):
        self._gl = _GLProxy(self.context())
        self._gl.glEnable(GL_DEPTH_TEST)
        self._gl.glEnable(GL_CULL_FACE)

        self._prog = QOpenGLShaderProgram(self)
        self._prog.addShaderFromSourceCode(QOpenGLShader.ShaderTypeBit.Vertex, VERTEX_SHADER_SRC)
        self._prog.addShaderFromSourceCode(QOpenGLShader.ShaderTypeBit.Fragment, FRAGMENT_SHADER_SRC)
        self._prog.link()

        static_bytes, self._static_verts = build_school_mesh(self.grid)
        self._static_vbo = QOpenGLBuffer(QOpenGLBuffer.Type.VertexBuffer)
        self._static_vbo.create()
        self._static_vbo.bind()
        self._static_vbo.allocate(static_bytes, len(static_bytes))
        self._static_vbo.release()

        self._dyn_vbo = QOpenGLBuffer(QOpenGLBuffer.Type.VertexBuffer)
        self._dyn_vbo.create()

    def resizeGL(self, w: int, h: int):
        if self._gl is not None:
            self._gl.glViewport(0, 0, max(1, w), max(1, h))

    def _bind_vbo_attribs(self, vbo: QOpenGLBuffer):
        vbo.bind()
        stride = 9 * 4
        for name, offset in (("a_pos", 0), ("a_norm", 12), ("a_col", 24)):
            loc = self._prog.attributeLocation(name)
            if loc >= 0:
                self._prog.enableAttributeArray(loc)
                self._prog.setAttributeBuffer(loc, GL_FLOAT, offset, 3, stride)

    def paintGL(self):
        if self._gl is None or self._prog is None:
            return
        o = self.owner
        danger = 1.0 if o.saiko.state == "YANDERE" else 0.0
        if o.lights_on:
            fog_col = QVector3D(0.08, 0.10, 0.16)
        elif danger > 0.5:
            fog_col = QVector3D(0.14, 0.02, 0.05)
        else:
            fog_col = QVector3D(0.02, 0.03, 0.06)

        self._gl.glClearColor(fog_col.x(), fog_col.y(), fog_col.z(), 1.0)
        self._gl.glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

        aspect = max(0.2, self.width() / max(1, self.height()))
        proj = QMatrix4x4()
        proj.perspective(68.0, aspect, 0.1, 45.0)

        cam_pos = QVector3D(o.px, 1.32, o.py)
        cos_p = math.cos(o.pitch)
        cam_dir = QVector3D(
            math.cos(o.ang) * cos_p,
            math.sin(o.pitch),
            math.sin(o.ang) * cos_p,
        )
        view = QMatrix4x4()
        view.lookAt(cam_pos, cam_pos + cam_dir, QVector3D(0.0, 1.0, 0.0))

        self._prog.bind()
        self._prog.setUniformValue("u_cam_pos", cam_pos)
        self._prog.setUniformValue("u_cam_dir", cam_dir)
        self._prog.setUniformValue("u_flash_on", 1.0 if (o.flashlight_on and o.battery > 0.0) else 0.0)
        self._prog.setUniformValue("u_lights_on", 1.0 if o.lights_on else 0.0)
        self._prog.setUniformValue("u_fog_col", fog_col)
        self._prog.setUniformValue("u_danger", danger)

        # 1. Static School 3D World
        ident = QMatrix4x4()
        self._prog.setUniformValue("u_model", ident)
        self._prog.setUniformValue("u_mvp", proj * view * ident)
        self._bind_vbo_attribs(self._static_vbo)
        self._gl.glDrawArrays(GL_TRIANGLES, 0, self._static_verts)
        self._static_vbo.release()

        # 2. Dynamic 3D Items
        items_bytes, items_verts = build_items_mesh(o.items, o.anim_t)
        if items_verts > 0:
            self._dyn_vbo.bind()
            self._dyn_vbo.allocate(items_bytes, len(items_bytes))
            self._bind_vbo_attribs(self._dyn_vbo)
            self._gl.glDrawArrays(GL_TRIANGLES, 0, items_verts)
            self._dyn_vbo.release()

        # 3. Articulated 3D Saiko facing player
        saiko_bytes, saiko_verts = build_saiko_mesh(o.saiko.state, o.anim_t)
        s_model = QMatrix4x4()
        s_model.translate(o.saiko.x, 0.0, o.saiko.y)
        face_deg = math.degrees(math.atan2(o.px - o.saiko.x, o.py - o.saiko.y))
        s_model.rotate(face_deg, 0.0, 1.0, 0.0)
        self._prog.setUniformValue("u_model", s_model)
        self._prog.setUniformValue("u_mvp", proj * view * s_model)
        self._dyn_vbo.bind()
        self._dyn_vbo.allocate(saiko_bytes, len(saiko_bytes))
        self._bind_vbo_attribs(self._dyn_vbo)
        self._gl.glDrawArrays(GL_TRIANGLES, 0, saiko_verts)
        self._dyn_vbo.release()

        self._prog.release()

    def mousePressEvent(self, event):
        self.setFocus()
        self._drag_last = event.position()

    def mouseMoveEvent(self, event):
        if self._drag_last is not None:
            cur = event.position()
            dx = cur.x() - self._drag_last.x()
            dy = cur.y() - self._drag_last.y()
            self._drag_last = cur
            self.owner.ang += dx * 0.0065
            self.owner.pitch = max(-0.85, min(0.85, self.owner.pitch - dy * 0.0055))

    def mouseReleaseEvent(self, event):
        self._drag_last = None

    def keyPressEvent(self, event):
        self.owner._handle_key(event.key(), True)

    def keyReleaseEvent(self, event):
        self.owner._handle_key(event.key(), False)

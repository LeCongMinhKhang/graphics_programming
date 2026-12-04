import OpenGL.GL as GL
import numpy as np
import ctypes
import os
import sys
import cv2
import logging
from pathlib import Path

from src.tools import generate_colors

logger = logging.getLogger(__name__)
MAX_LIGHTS = 16
MATERIAL_KEYS = ("Ka", "Kd", "Ks", "Ns")  # sampler units 0, 1, 2, 3 in this order
# Ka, Kd, Ks are RGB (vec3 factor), Ns (shininess) is a scalar (float factor)
DEFAULT_MATERIAL = {
  "Ka": [1, 1, 1],
  "Kd": [1, 1, 1],
  "Ks": [1, 1, 1],
  "Ns": 32.0,
}
MATERIAL_FACTOR = {
  "Ka": 0.1,
  "Kd": 0.8,
  "Ks": 1.0,
}


class Pipeline:
  ### buffers ###
  # self.objects contains object dicts {
  #     "vao": <VAO>,
  #     "program_id": program_idx,
  #     "gl_mode": gl_mode,
  #     "materials": [<material>, ...],
  #     "parts": [{"offset", "count", "material": <index in "materials">}, ...]
  #     "uniforms": [<object-specific uniform dict>, ...],
  # }
  # with <material> = {"factors": {Ka, Kd, Ks, Ns}, "textures": {Ka, Kd, Ks, Ns}}
  # (texture entries are GL texture ids, or None).
  # A freed object is replaced by None so that object ids stay stable.
  #
  # The pipeline knows nothing about color modes: it always binds the material textures
  # (white when a slot has none) and uploads the factors. Whether the textures are used
  # is decided by the shaders, through uniforms (e.g. isTextured) set from outside.
  #
  # Vertex attribute layout (shared contract with the shaders):
  #   0: position (vec3)
  #   1: uv (vec2), optional
  #   2: normal (vec3)
  #   3: color (vec3), optional, white when not given (multiplies Kd)
  #
  # Fragment samplers: ka_map (unit 0), kd_map (unit 1), ks_map (unit 2), ns_map (unit 3)
  # Fragment factors (set before every part is drawn):
  #   ka_factor, kd_factor, ks_factor (vec3), ns_factor (float)

  def __init__(self):
    self.objects = []
    self.programs = []  # list of programs (<Shader>, <Umanager>)
    self.default_programs_id = {}
    self._fbo_key = None

    self.default_programs_id["depth"] = self.create_program(
      vert_shader="./shaders/interp.vert", frag_shader="./shaders/depth.frag"
    )  # shader program needed for depth pipeline mode
    self.default_programs_id["masks"] = self.create_program(
      vert_shader="./shaders/interp.vert", frag_shader="./shaders/masks.frag"
    )  # shader program needed for masks pipeline mode
    self.default_programs_id["overlay"] = self.create_program(
      vert_shader="./shaders/quad.vert", frag_shader="./shaders/quad.frag"
    )  # shader program needed for overlay drawings
    self.empty_vao = GL.glGenVertexArrays(1)  # need a vao without attributes for overlay drawings

  @staticmethod
  def _upload_static(uma, static_uniforms):
    if static_uniforms is None:
      return
    for uniform in static_uniforms:
      if (
        not isinstance(uniform, dict)
        or "name" not in uniform
        or "value" not in uniform
        or "type" not in uniform
      ):
        logger.error('static_uniforms vector should contain dict("name": n, "value": v, "type": t)')
        continue
      if "transpose" in uniform:
        uma.upload_uniform(uniform["value"], uniform["name"], uniform["type"], uniform["transpose"])
      else:
        uma.upload_uniform(uniform["value"], uniform["name"], uniform["type"])
      logger.debug("Static uniform %s added", uniform["name"])

  @staticmethod
  def _init_samplers(uma):
    # set once per program: ka_map=0, kd_map=1, ks_map=2, ns_map=3 (location -1 is ignored
    # by GL, so programs that don't declare these samplers are unaffected)
    for unit, key in enumerate(MATERIAL_KEYS):
      uma.upload_uniform(unit, f"{key.lower()}_map", "int")

  @staticmethod
  def _factor(key, value):
    """Converts a material value to a factor: float32 scalar for Ns, float32 (3,) otherwise."""
    try:
      if key == "Ns":
        return np.float32(np.asarray(value, dtype=np.float32).reshape(-1)[0])
      return np.asarray([MATERIAL_FACTOR[key] * v for v in value], dtype=np.float32).reshape(3)
    except (TypeError, ValueError, IndexError) as e:
      print(e)
      logger.error("unrecognized material entry for %s: %r", key, value)
      exit(1)

  @staticmethod
  def _build_material(mat, fallback=None):
    """
    Builds an internal material from a user material {"Ka", "Kd", "Ks", "Ns"}.
    Each property is a value (RGB triplet, or a number for Ns) or a path to a texture file.
    A missing property is taken from <fallback> (an internal material) when given,
    from DEFAULT_MATERIAL otherwise.
    A texture property has a factor of 1 (the texture is multiplied by it in the shader).
    """
    factors, textures = {}, {}
    for k in MATERIAL_KEYS:
      entry = mat.get(k)
      if entry is None:
        if fallback is not None:
          factors[k], textures[k] = fallback["factors"][k], fallback["textures"][k]
          continue
        entry = DEFAULT_MATERIAL[k]
      if isinstance(entry, (str, Path)):
        if not Path(entry).exists():
          logger.error('no file exists at "%s"', entry)
          exit(1)
        factors[k] = Pipeline._factor(k, DEFAULT_MATERIAL[k])
        textures[k] = UManager.setup_texture(str(entry))  # uploaded once, cached
      else:
        factors[k] = Pipeline._factor(k, entry)
        textures[k] = None
    return {"factors": factors, "textures": textures}

  def create_program(self, vert_shader, frag_shader, static_uniforms=None):
    if vert_shader is None or frag_shader is None:
      logger.error("need both vert_shader and frag_shader files when creating a program")
      exit(1)

    logger.debug("Loading shaders")
    shader = Shader(vert_shader, frag_shader)
    uma = UManager(shader)
    self.programs.append((shader, uma))
    program_id = len(self.programs) - 1
    logger.debug("Vertex shader: %s loaded\n\tFragment shader: %s loaded", vert_shader, frag_shader)

    self._init_samplers(uma)
    self._upload_static(uma, static_uniforms)
    return program_id

  def update_program(
    self, program_id, vert_shader=None, frag_shader=None, static_uniforms=None, mode="rgb"
  ):
    """
    Update a program or create one if program_id is -1
    :return: program_id (the new one if a program has been created)
    """
    if vert_shader is None and frag_shader is None and static_uniforms is None:
      logger.debug("all data parameter are None, no update performed")
      return program_id

    if program_id == -1:
      return self.create_program(vert_shader, frag_shader, static_uniforms)

    if mode == "depth":
      program_id = self.default_programs_id["depth"]
    elif vert_shader is not None and frag_shader is not None:
      if program_id < 0 or program_id >= len(self.programs):
        logger.error("out of bound program_id: %d not in [0, %d[", program_id, len(self.programs))
        exit(1)
      logger.debug("Loading shaders")
      old_shader, old_uma = self.programs[program_id]
      shader = Shader(vert_shader, frag_shader)
      uma = UManager(shader)
      self.programs[program_id] = (shader, uma)
      self._init_samplers(uma)
      if old_uma is not None:
        old_uma.destroy()
      if old_shader is not None:
        old_shader.destroy()
      logger.debug(
        "Vertex shader: %s loaded\n\tFragment shader: %s loaded", vert_shader, frag_shader
      )
    elif vert_shader is not None or frag_shader is not None:
      logger.debug("both shader files must be given at the same time, no shader update performed")

    if program_id < 0 or program_id >= len(self.programs):
      logger.error("out of bound program_id: %d not in [0, %d[", program_id, len(self.programs))
      exit(1)
    _, uma = self.programs[program_id]
    self._upload_static(uma, static_uniforms)
    return program_id

  def add_object(
    self,
    vertices,
    normals,
    program_id,
    mat_ids=None,
    materials=None,
    uvs=None,
    colors=None,
    indices=None,
    gl_mode=None,
    specific_static_uniforms=None,
    model_matrix=None,
  ):
    """
    :param vertices:   array (n, 3)
    :param normals:    array (n, 3)
    :param program_id: id of the program used to render the object
    :param mat_ids:    array (n,) of the vertices material indices, indexing `materials` directly.
                       A primitive takes the material of its first vertex.
    :param materials:  list of materials {"Ka", "Kd", "Ks", "Ns"}. Ka, Kd and Ks are an RGB
                       triplet (a factor) or a path to a texture file, Ns is a number or a
                       texture path. A missing property uses DEFAULT_MATERIAL's value.
                       When None, a single default (magenta) material is used.
    :param uvs:        array (n, 2) of texture coordinates
    :param colors:     array (n, 3) of per-vertex colors, multiplied with Kd in the shaders.
                       White when None.
    :param indices:    1D array of vertex indices
    :param gl_mode:    OpenGL primitive mode, GL_TRIANGLES by default
    :param specific_static_uniforms: uniforms of this object (e.g. the isTextured color mode)
    :return: object id
    """
    logger.debug("---------- Adding new object ----------")

    if vertices is None or len(vertices) == 0:
      logger.error("None or empty vertices parameter not accepted ")
      exit(1)
    if normals is None or len(normals) == 0:
      logger.error("None or empty normals parameter not accepted ")
      exit(1)
    if program_id is None:
      logger.error("None program_id parameter not accepted")
      exit(1)

    # drawing mode
    gl_mode = gl_mode if gl_mode is not None else GL.GL_TRIANGLES
    logger.debug("Draw mode set to %s", gl_mode)

    # checking for data arrays dimensions
    # vertices
    if vertices.ndim != 2 or vertices.shape[1] != 3:
      logger.error("Invalid vertices format")
      exit(1)
    n = vertices.shape[0]

    # normals
    if normals.ndim != 2 or normals.shape[1] != 3:
      logger.error("normals vector should be of shape (n, 3)")
      exit(1)
    if n != normals.shape[0]:
      logger.error(f"vertices and normals vector sizes doesn't match: {n} != {normals.shape[0]}")
      exit(1)

    # materials
    if materials is None or len(materials) == 0:
      if mat_ids is not None and len(mat_ids) != 0:
        logger.warning("providing material ids without materials, ignored.")
      materials = [{}]  # every property falls back to DEFAULT_MATERIAL
      mat_ids = np.zeros(n, dtype=np.int64)
    else:
      if mat_ids is None or len(mat_ids) == 0:
        logger.warning("providing materials without material ids, using the first material.")
        mat_ids = np.zeros(n, dtype=np.int64)
      else:
        mat_ids = np.asarray(mat_ids).astype(np.int64)
    if mat_ids.shape != (n,):
      logger.error("vertices and material ids vector sizes doesn't match")
      exit(1)
    if n > 0 and (mat_ids.min() < 0 or mat_ids.max() >= len(materials)):
      logger.error(
        "material index (%d) out of materials array (size %d)", mat_ids.max(), len(materials)
      )
      exit(1)

    # uvs
    if uvs is not None:
      if not (uvs.ndim == 2 and uvs.shape[1] == 2):
        logger.error(f"uvs vector should be of shape (n, 2), not {uvs.shape}")
        exit(1)
      if n != uvs.shape[0]:
        logger.error("vertices (%s) and uvs (%s) vector sizes doesn't match", n, uvs.shape[0])
        exit(1)

    # colors
    if colors is None or len(colors) == 0:
      colors = np.ones((n, 3), dtype=np.float32)  # so the colors doesnt render black
    else:
      colors = np.asarray(colors, dtype=np.float32)
      if colors.shape != (n, 3):
        logger.error("colors vector should be of shape (%d, 3), not %s", n, colors.shape)
        exit(1)

    # indices: always indexed to handle several materials/textures
    if indices is None:
      idx = np.arange(n, dtype=np.uint32)
    else:
      if indices.ndim != 1:
        logger.error("indices vector should be of dimension 1")
        exit(1)
      idx = indices.astype(np.uint32)
    if idx.size and idx.max() >= n:
      logger.error("indices vector contains %d that is out of range", idx.max())
      exit(1)

    # model matrix
    if model_matrix is None:
      model_matrix = np.identity(4)
    elif model_matrix.shape != (4, 4):
      logger.error(f"model matrix should be of shape (4, 4), not {model_matrix.shape}")
      exit(1)

    # shaders
    if program_id >= len(self.programs) or program_id < 0:
      logger.error("out of bound program_id: %d not in [0, %d[", program_id, len(self.programs))
      exit(1)

    # ---------- materials (checks texture files, uploads textures once) ----------
    built_materials = [self._build_material(mat) for mat in materials]

    # ---------- parts: split the index buffer into one range per material ----------
    group = {GL.GL_TRIANGLES: 3, GL.GL_LINES: 2, GL.GL_POINTS: 1}.get(gl_mode)
    if group is None:  # strips / fans / loops can't be split: use the first vertex's material
      groups = [(int(mat_ids[0]) if n else 0, idx)]
    else:
      prims = idx[: idx.size // group * group].reshape(-1, group)
      prim_mat = mat_ids[prims[:, 0]]
      groups = [(int(m), prims[prim_mat == m].ravel()) for m in np.unique(prim_mat)]

    parts, chunks, offset = [], [], 0
    for m, part_idx in groups:
      parts.append(
        {
          "offset": offset * 4,  # bytes (uint32 indices)
          "count": int(part_idx.size),
          "material": m,  # index in obj["materials"], resolved at draw time
        }
      )
      chunks.append(part_idx)
      offset += part_idx.size
    all_idx = np.concatenate(chunks).astype(np.uint32) if chunks else idx

    # ---------- load data to GPU ----------
    obj = {
      "gl_mode": gl_mode,
      "program_id": program_id,
      "materials": built_materials,
      "parts": parts,
    }

    # VBOs
    vao = VAO()
    obj["vao"] = vao
    vao.add_vbo(0, vertices.astype(np.float32), ncomponents=3)
    vao.add_vbo(1, colors, ncomponents=3)
    if uvs is not None:
      vao.add_vbo(2, uvs.astype(np.float32), ncomponents=2)
    vao.add_vbo(3, normals.astype(np.float32), ncomponents=3)
    vao.vertex_count = n
    logger.debug("VBOs successfully created")

    # EBO
    vao.add_ebo(all_idx)
    logger.debug("EBO successfully created, %d indices", vao.index_count)

    # Uniforms
    model_uniform = {"name": "model", "value": model_matrix, "type": "mat4"}
    specific = (
      [] if specific_static_uniforms is None else [dict(u) for u in specific_static_uniforms]
    )  # copy to avoid shared instances
    obj["uniforms"] = specific + [model_uniform]

    self.objects.append(obj)
    return len(self.objects) - 1

  def update_object(
    self,
    obj_id,
    program_id=None,
    gl_mode=None,
    static_uniforms=None,
    model_matrix=None,
    materials=None,
  ):
    """
    :param materials: list of (material_id, material) pairs. material_id is an index in the
                      object's materials, or -1 to apply <material> to all of them.
                      A property missing from <material> keeps the current one, so
                      [(-1, {"Ns": 128.0})] only changes the shininess.
    """
    if obj_id < 0 or obj_id >= len(self.objects) or self.objects[obj_id] is None:
      logger.error("invalid object index: %d", obj_id)
      exit(1)
    obj = self.objects[obj_id]

    # program id
    if program_id is not None:
      if program_id < 0 or program_id >= len(self.programs):
        logger.error("out of bound program_id: %d not in [0, %d[", program_id, len(self.programs))
        exit(1)
      obj["program_id"] = program_id

    # drawing mode
    if gl_mode is not None:
      obj["gl_mode"] = gl_mode
      logger.debug("Draw mode set to %s", gl_mode)

    # materials
    if materials is not None:
      n_mat = len(obj["materials"])
      for mat_id, mat in materials:
        if mat_id == -1:  # apply to all materials
          targets = range(n_mat)
        elif 0 <= mat_id < n_mat:
          targets = [mat_id]
        else:
          logger.error("material index (%d) out of materials array (size %d)", mat_id, n_mat)
          exit(1)
        for i in targets:
          obj["materials"][i] = self._build_material(mat, fallback=obj["materials"][i])

    new_uniforms = [] if static_uniforms is None else [dict(u) for u in static_uniforms]

    # model matrix
    if model_matrix is not None:
      if model_matrix.shape != (4, 4):
        logger.error(f"model matrix should be of shape (4, 4), not {model_matrix.shape}")
        exit(1)
      new_uniforms.append({"name": "model", "value": model_matrix, "type": "mat4"})

    for uniform in new_uniforms:
      for old_unif in obj["uniforms"]:
        if old_unif["name"] == uniform["name"]:
          if old_unif["type"] != uniform["type"]:
            logger.warning(
              "changing the %s uniform type from %s to %s",
              old_unif["name"],
              old_unif["type"],
              uniform["type"],
            )
            old_unif["type"] = uniform["type"]
          old_unif["value"] = uniform["value"]
          break
      else:
        obj["uniforms"].append(uniform)  # already a copy

  def upload_static_uniforms(self, obj_id, static_uniforms=None):
    obj = self.objects[obj_id]
    uma = self.programs[obj["program_id"]][1]
    extra = [] if static_uniforms is None else list(static_uniforms)
    for uniform in list(obj["uniforms"]) + extra:
      if "transpose" in uniform:
        uma.upload_uniform(uniform["value"], uniform["name"], uniform["type"], uniform["transpose"])
      else:
        uma.upload_uniform(uniform["value"], uniform["name"], uniform["type"])

  def draw(self, uniforms=None, to_draw=None, mode="rgb"):
    """
    Draws objects with OpenGL.
    The objects to be rendered are indexed by loading order.

    :param uniforms: uniforms to upload for this draw call (dynamic ones)
    :param to_draw: index list of objects to be rendered.
                    All objects are rendered when parameter not provided.
    :param mode: {"rgb", "depth", "masks", "labels"}
    """
    dynamic_uniforms = [] if uniforms is None else list(uniforms)

    def draw_object(obj, mask_color=None):
      vao = obj["vao"]
      gl_mode = obj["gl_mode"]
      specific_uniforms = obj["uniforms"]

      mask_color_uniform = []
      match mode:
        case "rgb" | "labels":
          shader, uma = self.programs[obj["program_id"]]
        case "depth":
          shader, uma = self.programs[self.default_programs_id["depth"]]
        case "masks":
          shader, uma = self.programs[self.default_programs_id["masks"]]
          mask_color_uniform = [{"name": "iColor", "value": mask_color, "type": "vec3"}]
        case _:
          logger.error(
            'unknown pipeline draw mode "%s", should be in {"rgb", "depth", "masks", "labels"}',
            mode,
          )
          exit(1)
      vao.activate()  # bind VAO
      GL.glUseProgram(shader.render_idx)

      # upload non-static uniforms
      # specific_uniforms must be also updated for each object
      for uniform in dynamic_uniforms + list(specific_uniforms) + mask_color_uniform:
        if "transpose" in uniform:
          uma.upload_uniform(
            uniform["value"], uniform["name"], uniform["type"], uniform["transpose"]
          )
        else:
          uma.upload_uniform(uniform["value"], uniform["name"], uniform["type"])

      if mode in ("rgb", "labels"):
        # one draw call per part: re-point the samplers and factors between parts.
        # Textures are always bound (white for empty slots)
        white = UManager.white_texture()
        for part in obj["parts"]:
          material = obj["materials"][part["material"]]
          for unit, key in enumerate(MATERIAL_KEYS):
            tid = material["textures"][key]
            GL.glActiveTexture(GL.GL_TEXTURE0 + unit)
            GL.glBindTexture(GL.GL_TEXTURE_2D, tid if tid is not None else white)
            uma.upload_uniform(
              material["factors"][key],
              f"{key.lower()}_factor",
              "float" if key == "Ns" else "vec3",
            )
          GL.glDrawElements(
            gl_mode, part["count"], GL.GL_UNSIGNED_INT, ctypes.c_void_p(part["offset"])
          )
        GL.glActiveTexture(GL.GL_TEXTURE0)
      else:  # depth / masks don't need materials: one call for the whole EBO
        GL.glDrawElements(gl_mode, vao.index_count, GL.GL_UNSIGNED_INT, None)
      vao.deactivate()

    if to_draw is None:
      mask_colors = generate_colors(len(self.objects))
      for obj, mask_color in zip(self.objects, mask_colors):
        if obj is not None:
          draw_object(obj, mask_color)
    else:
      to_draw = list(to_draw)
      mask_colors = generate_colors(len(to_draw))
      for idx, mask_color in zip(to_draw, mask_colors):
        obj = self.objects[idx]
        if obj is not None:
          draw_object(obj, mask_color)

  def free_object(self, obj_id):
    obj = self.objects[obj_id]
    if obj is None:
      return
    obj["vao"].destroy()
    self.objects[obj_id] = None  # keep ids of the other objects stable

  def destroy(self):
    for obj in self.objects:
      if obj is not None:
        obj["vao"].destroy()
    for shader, uma in self.programs:
      if uma is not None:
        uma.destroy()
      if shader is not None:
        shader.destroy()
    self.objects.clear()
    self.programs.clear()
    self._free_offscreen()
    UManager.destroy_textures()
    logger.debug("Allocated buffers freed")

  def _ensure_offscreen(self, width, height, float_color=False):
    key = (width, height, float_color)
    if self._fbo_key == key:
      return
    self._free_offscreen()

    internal = GL.GL_RGBA32F if float_color else GL.GL_RGBA8
    self._color_rb = GL.glGenRenderbuffers(1)
    GL.glBindRenderbuffer(GL.GL_RENDERBUFFER, self._color_rb)
    GL.glRenderbufferStorage(GL.GL_RENDERBUFFER, internal, width, height)

    self._depth_rb = GL.glGenRenderbuffers(1)
    GL.glBindRenderbuffer(GL.GL_RENDERBUFFER, self._depth_rb)
    GL.glRenderbufferStorage(GL.GL_RENDERBUFFER, GL.GL_DEPTH_COMPONENT24, width, height)

    self._fbo = GL.glGenFramebuffers(1)
    GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, self._fbo)
    GL.glFramebufferRenderbuffer(
      GL.GL_FRAMEBUFFER, GL.GL_COLOR_ATTACHMENT0, GL.GL_RENDERBUFFER, self._color_rb
    )
    GL.glFramebufferRenderbuffer(
      GL.GL_FRAMEBUFFER, GL.GL_DEPTH_ATTACHMENT, GL.GL_RENDERBUFFER, self._depth_rb
    )
    if GL.glCheckFramebufferStatus(GL.GL_FRAMEBUFFER) != GL.GL_FRAMEBUFFER_COMPLETE:
      logger.error("offscreen framebuffer incomplete")
      exit(1)
    self._fbo_key = key

  def _free_offscreen(self):
    if self._fbo_key is None:
      return
    GL.glDeleteFramebuffers(1, [self._fbo])
    GL.glDeleteRenderbuffers(2, [self._color_rb, self._depth_rb])
    self._fbo_key = None

  def render_to_array(self, uniforms, to_draw, mode="rgb", size=(640, 480), float_color=False):
    """Render <to_draw> objects offscreen and return an (h, w, 4) array, top row first."""
    width, height = size

    # save state (tkinter's default framebuffer is not always 0)
    prev_fbo = GL.glGetIntegerv(GL.GL_FRAMEBUFFER_BINDING)
    prev_viewport = GL.glGetIntegerv(GL.GL_VIEWPORT)
    prev_clear = GL.glGetFloatv(GL.GL_COLOR_CLEAR_VALUE)

    self._ensure_offscreen(width, height, float_color)

    try:
      GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, self._fbo)
      GL.glViewport(0, 0, width, height)
      GL.glClearColor(0, 0, 0, 0)
      GL.glClear(GL.GL_COLOR_BUFFER_BIT | GL.GL_DEPTH_BUFFER_BIT)

      self.draw(uniforms=uniforms, to_draw=to_draw, mode=mode)

      GL.glPixelStorei(GL.GL_PACK_ALIGNMENT, 1)
      if float_color:
        raw = GL.glReadPixels(0, 0, width, height, GL.GL_RGBA, GL.GL_FLOAT)
        img = np.frombuffer(raw, dtype=np.float32)
      else:
        raw = GL.glReadPixels(0, 0, width, height, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE)
        img = np.frombuffer(raw, dtype=np.uint8)
      img = img.reshape(height, width, 4)
      return np.flipud(img).copy()  # OpenGL is bottom-up
    finally:
      GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, int(prev_fbo))
      GL.glViewport(*[int(v) for v in prev_viewport])
      GL.glClearColor(*prev_clear)

  def draw_overlay(self, rgba):
    shader, uma = self.programs[self.default_programs_id["overlay"]]

    # setup overlay texture (unit 0)
    uma.bind_texture("overlay", "overlay", 0, rgba, update=True)
    GL.glUseProgram(shader.render_idx)
    depth_on = GL.glIsEnabled(GL.GL_DEPTH_TEST)
    cull_on = GL.glIsEnabled(GL.GL_CULL_FACE)
    GL.glDisable(GL.GL_DEPTH_TEST)
    GL.glDisable(GL.GL_CULL_FACE)
    GL.glEnable(GL.GL_BLEND)
    GL.glBlendFunc(GL.GL_SRC_ALPHA, GL.GL_ONE_MINUS_SRC_ALPHA)

    GL.glBindVertexArray(self.empty_vao)
    GL.glDrawArrays(GL.GL_TRIANGLES, 0, 3)
    GL.glBindVertexArray(0)

    GL.glDisable(GL.GL_BLEND)
    if depth_on:
      GL.glEnable(GL.GL_DEPTH_TEST)
    if cull_on:
      GL.glEnable(GL.GL_CULL_FACE)
    GL.glActiveTexture(GL.GL_TEXTURE0)


class VAO(object):
  def __init__(self):
    self.vao = GL.glGenVertexArrays(1)
    GL.glBindVertexArray(self.vao)
    GL.glBindVertexArray(0)
    self.vbo = {}
    self.ebo = None
    self.index_count = 0
    self.vertex_count = 0
    self._destroyed = False

  def add_vbo(
    self, location, data, ncomponents=3, dtype=GL.GL_FLOAT, normalized=False, stride=0, offset=None
  ):
    data = np.ascontiguousarray(data)
    self.vertex_count = data.shape[0]
    self.activate()  # VAO
    buffer_idx = GL.glGenBuffers(1)
    GL.glBindBuffer(GL.GL_ARRAY_BUFFER, buffer_idx)
    GL.glBufferData(GL.GL_ARRAY_BUFFER, data, GL.GL_STATIC_DRAW)
    GL.glVertexAttribPointer(location, ncomponents, dtype, normalized, stride, offset)
    GL.glEnableVertexAttribArray(location)
    self.vbo[location] = buffer_idx
    self.deactivate()  # VAO

  def add_ebo(self, indices):
    indices = np.ascontiguousarray(indices)
    self.index_count = indices.shape[0]
    self.activate()
    self.ebo = GL.glGenBuffers(1)
    GL.glBindBuffer(GL.GL_ELEMENT_ARRAY_BUFFER, self.ebo)
    GL.glBufferData(GL.GL_ELEMENT_ARRAY_BUFFER, indices, GL.GL_STATIC_DRAW)
    self.deactivate()

  def destroy(self):
    if self._destroyed:
      return
    self._destroyed = True
    GL.glDeleteVertexArrays(1, np.array([self.vao], dtype=np.uint32))
    if self.vbo:
      GL.glDeleteBuffers(len(self.vbo), np.array(list(self.vbo.values()), dtype=np.uint32))
    if self.ebo is not None:
      GL.glDeleteBuffers(1, np.array([self.ebo], dtype=np.uint32))
    self.vbo = {}
    self.ebo = None

  def activate(self):
    GL.glBindVertexArray(self.vao)

  def deactivate(self):
    GL.glBindVertexArray(0)


class UManager(object):
  """
  UManager manages textures and uniforms upload.
  A UManager instance is bound to a shader program.

  Textures:
  texture files are uploaded to the GPU once and cached by path in UManager.textures
  ({path: texture_id}), shared across all programs. Texture units are NOT stored with the
  textures: a unit is chosen when binding (bind_texture, or directly in Pipeline.draw).
  """

  textures = {}  # {<path>: <texture_id>}, shared across all UManager instances
  WHITE = "__white__"  # name of the 1x1 white texture bound to empty slots

  def __init__(self, shader):
    self.shader = shader

  def destroy(self):
    pass

  @classmethod
  def destroy_textures(cls):
    ids = list(cls.textures.values())
    if ids:
      GL.glDeleteTextures(len(ids), np.array(ids, dtype=np.uint32))
    cls.textures.clear()

  @classmethod
  def setup_texture(cls, path, image_array=None, update=False):
    """Upload the texture once (or re-upload when update=True). Returns the texture id."""
    texture_id = cls.textures.get(path)
    if texture_id is not None and not update:
      return texture_id
    texture_id = cls.create_texture(path, image_array, texture_id)
    cls.textures[path] = texture_id
    return texture_id

  @classmethod
  def white_texture(cls):
    if cls.WHITE not in cls.textures:
      cls.setup_texture(cls.WHITE, image_array=np.full((1, 1, 4), 255, dtype=np.uint8))
    return cls.textures[cls.WHITE]

  @staticmethod
  def create_texture(image_path, image_array=None, texture_id=None):
    """
    GPU-wide part: load the image and upload it as a texture object.
    Independent of any shader program. Returns the texture id.
    If image_array is not None, image_path will be used as texture name.
    :param texture_id: if not None, updates the texture
    """
    if image_array is not None:
      rgba_image = np.ascontiguousarray(image_array)
    else:
      rgba_image = UManager.load_texture(image_path)

    if texture_id is None:
      texture_id = GL.glGenTextures(1)
      logger.debug("new texture created")

    GL.glBindTexture(GL.GL_TEXTURE_2D, texture_id)

    GL.glPixelStorei(GL.GL_UNPACK_ALIGNMENT, 1)
    GL.glTexImage2D(
      GL.GL_TEXTURE_2D,
      0,
      GL.GL_RGBA,
      rgba_image.shape[1],  # width
      rgba_image.shape[0],  # height
      0,
      GL.GL_RGBA,
      GL.GL_UNSIGNED_BYTE,
      rgba_image,
    )
    GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_LINEAR)
    GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MAG_FILTER, GL.GL_LINEAR)

    return texture_id

  @staticmethod
  def load_texture(filename):
    # Keep 4 channels when present. Always RGBA so each row is 4-byte aligned
    # (GL_UNPACK_ALIGNMENT defaults to 4; odd-width RGB uploads scramble colors).
    img = cv2.imread(str(filename), cv2.IMREAD_UNCHANGED)
    if img is None:
      raise FileNotFoundError(filename)
    if img.ndim == 2:
      img = cv2.cvtColor(img, cv2.COLOR_GRAY2RGBA)
    elif img.shape[2] == 4:
      img = cv2.cvtColor(img, cv2.COLOR_BGRA2RGBA)
    else:
      img = cv2.cvtColor(img, cv2.COLOR_BGR2RGBA)
    img = cv2.flip(img, 0)  # opengl convention
    return np.ascontiguousarray(img)

  def bind_texture(self, sampler_name, path, unit, image_array=None, update=False):
    """Bind a texture to <unit> and point this program's sampler at it."""
    texture_id = UManager.setup_texture(path, image_array, update)
    GL.glUseProgram(self.shader.render_idx)  # glUniform1i acts on the current program
    GL.glActiveTexture(GL.GL_TEXTURE0 + unit)
    GL.glBindTexture(GL.GL_TEXTURE_2D, texture_id)
    location = GL.glGetUniformLocation(self.shader.render_idx, sampler_name)
    if location != -1:
      GL.glUniform1i(location, unit)

  def upload_uniform(self, value, name, dtype, transpose=None):
    program = self.shader.render_idx
    GL.glUseProgram(program)
    location = GL.glGetUniformLocation(program, name)
    match dtype:
      # scalars
      case "bool":
        GL.glUniform1i(location, int(value))
      case "int":
        GL.glUniform1i(location, np.int32(value))
      case "uint":
        GL.glUniform1ui(location, np.uint32(value))
      case "float":
        GL.glUniform1f(location, np.float32(value))
      case "double":
        GL.glUniform1d(location, np.float64(value))

      # vectors
      # bool, int
      case "bvec2" | "ivec2":
        GL.glUniform2iv(location, 1, value)
      case "bvec3" | "ivec3":
        GL.glUniform3iv(location, 1, value)
      case "bvec4" | "ivec4":
        GL.glUniform4iv(location, 1, value)
      # uint
      case "uvec2":
        GL.glUniform2uiv(location, 1, value)
      case "uvec3":
        GL.glUniform3uiv(location, 1, value)
      case "uvec4":
        GL.glUniform4uiv(location, 1, value)
      # float
      case "vec2" | "fvec2":
        GL.glUniform2fv(location, 1, value)
      case "vec3" | "fvec3":
        GL.glUniform3fv(location, 1, value)
      case "vec4" | "fvec4":
        GL.glUniform4fv(location, 1, value)
      # double
      case "dvec2":
        GL.glUniform2dv(location, 1, value)
      case "dvec3":
        GL.glUniform3dv(location, 1, value)
      case "dvec4":
        GL.glUniform4dv(location, 1, value)

      # matrices
      case "mat2" | "mat2x2":
        GL.glUniformMatrix2fv(location, 1, True if transpose is None else transpose, value)
      case "mat3" | "mat3x3":
        GL.glUniformMatrix3fv(location, 1, True if transpose is None else transpose, value)
      case "mat4" | "mat4x4":
        GL.glUniformMatrix4fv(location, 1, True if transpose is None else transpose, value)

      # lights
      case "lights":
        n = min(len(value), MAX_LIGHTS)
        for i, light in enumerate(value[:n]):

          def loc(field, i=i):
            return GL.glGetUniformLocation(program, f"lights[{i}].{field}")

          GL.glUniform3f(loc("position"), *light.position)
          GL.glUniform3f(loc("color"), *light.color)
          GL.glUniform1f(loc("intensity"), light.intensity)

      # invalid type (samplers are no longer uniforms: see Pipeline._init_samplers / draw)
      case _:
        logger.error("No uniform type matching %s", dtype)
        exit(1)


class Shader:
  """Helper class to create and automatically destroy shader program"""

  def __init__(self, vertex_source, fragment_source):
    """Shader can be initialized with raw strings or source file names"""
    self.render_idx = None
    vert = self._compile_shader(vertex_source, GL.GL_VERTEX_SHADER)
    frag = self._compile_shader(fragment_source, GL.GL_FRAGMENT_SHADER)
    if vert and frag:
      self.render_idx = GL.glCreateProgram()  # pylint: disable=E1111
      GL.glAttachShader(self.render_idx, vert)
      GL.glAttachShader(self.render_idx, frag)
      GL.glLinkProgram(self.render_idx)
      GL.glDeleteShader(vert)
      GL.glDeleteShader(frag)
      status = GL.glGetProgramiv(self.render_idx, GL.GL_LINK_STATUS)
      if not status:
        logger.error(GL.glGetProgramInfoLog(self.render_idx).decode("ascii"))
        sys.exit(1)

  def destroy(self):
    if self.render_idx:
      GL.glUseProgram(0)
      GL.glDeleteProgram(self.render_idx)
      self.render_idx = None

  @staticmethod
  def _compile_shader(src, shader_type):
    if os.path.exists(src):
      with open(src, "r") as f:
        src = f.read()
    src = src.decode("ascii") if isinstance(src, bytes) else src
    shader = GL.glCreateShader(shader_type)
    GL.glShaderSource(shader, src)
    GL.glCompileShader(shader)
    status = GL.glGetShaderiv(shader, GL.GL_COMPILE_STATUS)
    if not status:
      log = GL.glGetShaderInfoLog(shader).decode("ascii")
      GL.glDeleteShader(shader)
      numbered = "\n".join("%3d: %s" % (i + 1, line) for i, line in enumerate(src.splitlines()))
      logger.error("Compile failed for %s\n%s\n%s" % (shader_type, log, numbered))
      sys.exit(1)
    return shader

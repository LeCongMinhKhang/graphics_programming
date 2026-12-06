from src.scene import Scene, AppOgl
import src.transform as transform
from src.shape_generators.two_dee import rectangle

from types import MethodType


def scenes(gl_app: AppOgl):
  scenes = {}

  def build_scene(self):
    self.program_name = "rose"

    self.create_program(
      self.program_name,
      "./shaders/lighting.vert",
      "./shaders/rose.frag",
    )

    width = 4
    data_f = lambda: rectangle.generate(width, width * 9 / 16, 0)
    obj, _ = self.add_object("screen", data_f=data_f)
    self.update_object(
      obj,
      program_name=self.program_name,
      materials="matte",
    )

  name = "rose"
  scene = Scene(gl_app)
  scene.build_scene = MethodType(build_scene, scene)
  scenes[name] = scene

  return scenes

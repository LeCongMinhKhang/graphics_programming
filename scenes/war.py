from src.scene import Scene, AppOgl
import src.transform as transform
from types import MethodType
from src.parsefile import parseFile
from src.shape_generators.two_dee import rectangle
from src.light import Light
from src.trimmer import stitched

def scenes(gl_app: AppOgl):
  scenes = {}

  def build_scene(self):
    self.update_object( # *thing will spread the result of thing into positional args, this just happens to works out lol
      *self.add_object("fort", data_f=lambda: parseFile(path=stitched("inputs/obj/2fort/slim2fort.obj"))),
      model_matrix=transform.translate(z=-10) @ transform.scale(10) @ transform.rotate(axis=(1,0,0),angle = 90),
    )
    # def genGround():
    #   data = rectangle.generate(height=1000,width=1000)
    #   data["materials"] = [{"Kd": "inputs/obj/2fort/2fort_material_124.png"}]
    #   data["colors"] = None
    #   return data
    # self.update_object(
    #   *self.add_object("ground", data_f=genGround ),
    #   model_matrix=transform.translate(y=250),
      
    # )
    self.update_object( # *thing will spread the result of thing into positional args, this just happens to works out lol
      *self.add_object("dead_medic", data_f=lambda: parseFile(path="inputs/obj/medic tf2/medicgibs.obj")),
      model_matrix=transform.translate(x=25,y=150,z=5) @ transform.rotate(axis=(0,0,1),angle = 67),
    )
    self.update_object( # *thing will spread the result of thing into positional args, this just happens to works out lol
      *self.add_object("medic", data_f=lambda: parseFile(path="inputs/obj/medic tf2/medic.obj")),
      model_matrix=transform.translate(x=-25,y=100),
    )
    self.update_object( # *thing will spread the result of thing into positional args, this just happens to works out lol
      *self.add_object("heavy", data_f=lambda: parseFile(path="inputs/obj/heavy tf2/heavy.obj")),
      model_matrix=transform.translate(y=-100),
    )
    self.update_object( # *thing will spread the result of thing into positional args, this just happens to works out lol
      *self.add_object("dead_soldier", data_f=lambda: parseFile(path="inputs/obj/soldier tf2/soldiergibs.obj")),
      model_matrix=transform.translate(x=-100,y=25,z=5) @ transform.rotate(axis=(0,0,1),angle = -42),
    )
    self.update_object( # *thing will spread the result of thing into positional args, this just happens to works out lol
      *self.add_object("soldier", data_f=lambda: parseFile(path="inputs/obj/soldier tf2/soldier.obj")),
      model_matrix=transform.translate(x=50),
    )
    lights = [
      Light(position=(0.0, 100.0, 0.0), color=(1, 1, 1), intensity=1),
    ]
    self.add_lights(lights=lights)

  name = "!!war"
  scene = Scene(gl_app)
  scene.build_scene = MethodType(build_scene, scene)
  scenes[name] = scene

  return scenes

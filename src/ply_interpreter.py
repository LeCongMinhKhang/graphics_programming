# from OpenGL import GL
# import numpy as np
from pathlib import Path
import numpy as np
import logging
import struct

from shape_generators import tools

logger = logging.getLogger(__name__)

### utils
def _invalid(whatIsWrong,itIs,shouldBe):
  logger.error(f"Invalid {whatIsWrong}: {itIs} (should be {shouldBe})")
  exit(1)

def _nextLine(f):
  return (" ".join(f.readline().decode("utf-8").strip().split())).split(" ")

def _unroll_triangle_fan(indices):
  
  corners = [indices[0], indices[1], indices[2]]
  for i in range(3, len(indices)):
    corners += [indices[0], indices[i - 1], indices[i]]
  return corners
  # hub = indices[0]
  # previous = indices[2]
  # decompressed_indices = [hub, indices[1], previous]
  # for i in indices[3:]:
  #   decompressed_indices.append(hub)
  #   decompressed_indices.append(previous)
  #   decompressed_indices.append(i)
  #   previous = i
  # return decompressed_indices

### core

# vvv Nonsense ignore my initial draft of how it works

# [ [fieldData |> dataparse |> kwarg] |> kwargs |> parsed vertex]
#                                        ^----^ = lambda: curr = lazyParse; while curr is a function: curr = curr()
#   ^-------------------------------^ = _property(fieldName,fieldType,dataParser,inner = None,base) :: lambda **kwargs: inner(fieldName = dataParser(fieldType),**kwargs) if inner is not None else base(**kwargs) #let this lambda be called lazyParse
#                                                                                         ^--^ = _parseVertex(x,y,z,nx,ny,nz,s,t,r,g,b,a)
# ^-------------------------------------------------------------^ = _elementVertex(count)

# uhhhh tldr, the header creates a nested lambda function that intrinsicly encodes the correct order and type of parsing for each of that element

def _parseVertex(
  data,
  hasNormal = True ,
  hasUv = True ,
  x     = None ,
  y     = None ,
  z     = None ,
  nx    = None ,
  ny    = None ,
  nz    = None ,
  s     = None ,
  t     = None ,
  red   = None ,
  green = None ,
  blue  = None ,
  **kwargs
):
  
  if None in (x,y,z):
    _invalid("vertex coordinate","some are missing","a number")
  data["vertices"].append([x,y,z])

  if None not in (nx,ny,nz) and hasNormal:
    data["normals"].append([nx,ny,nz])
  else:
    hasNormal = False
  
  if None not in (s,t) and hasUv:
    data["uvs"].append([s,t])
  else:
    hasUv = False
  
  if (red,green,blue) != (None,None,None):
    data["materials"].append({ # Default materials settings TODO actually put in reasonable numbers
      "Ka": [1.0,1.0,1.0],
      "Kd": [red/255,green/255,blue/255], # idk if anyone uses anything else other than uchar for rgb values, fix this if problems comes up
      "Ks": [1.0,1.0,1.0],
      "Ns": 1,
    })
    data["mat_ids"].append(len(data["materials"]))
  else:
    data["mat_ids"].append(0)
  return hasNormal, hasUv
    
def _parseFace(
  data,
  vertex_indices,
  **kwargs
):
  if len(vertex_indices) < 3:
    _invalid("face corner count",len(vertex_indices),">= 3")
  if len(vertex_indices) > 3:
    vertex_indices = _unroll_triangle_fan(vertex_indices)
  data["indices"] += vertex_indices
  
def _elementVertex(data, hasNormal, hasUv, body, lazyParsing, count):
  logger.debug(f"Parsing {count} vertex elements")
  onePercent = max(count//100, 10_000)
  for i in range(count):
    if i % onePercent == 0 : print(f"  {i}/{count}", end="\r")
    properties = lazyParsing(body=body)
    hasNormal, hasUv = _parseVertex(data, hasNormal, hasUv,**properties)
  print()
  return hasNormal, hasUv

def _elementFace(data, hasNormal, hasUv, body, lazyParsing, count):
  logger.debug(f"Parsing {count} face elements")
  onePercent = max(count//100, 10_000)
  for i in range(count):
    if i % onePercent == 0 : print(f"  {i}/{count}", end="\r")
    properties = lazyParsing(body=body)
    _parseFace(data,**properties)
  print()
  return hasNormal, hasUv

def _elementBase(data, hasNormal, hasUv, body, lazyParsing, count, name):
  logger.debug(f"Ignoring {count} element {name}")
  onePercent = max(count//100, 10_000)
  for i in range(count):
    if i % onePercent == 0 : print(f"  {i}/{count}", end="\r")
    lazyParsing(body=body)
  print()
  return hasNormal, hasUv

def _asciiParse(dtype,body):
  buff = bytearray()
  while True:
    byte = body.read(1)
    if not byte:
      break
    if byte in (b" ", b"\t", b"\n", b"\r", b"\v", b"\f",):
      if not buff: continue  
      else: break
    buff.extend(byte)
  string = buff.decode("utf-8")
  match dtype:
    case "char" | "uchar" | "short" | "ushort" | "int" | "uint":      
      return int(string)
    case "float" | "double":
      return float(string)
    case a:
      _invalid("type",a,"https://paulbourke.net/dataformats/ply/")

parseConfigurations = { # Yeah yeah "oh theres a python function that does that" and all
  "char"   : (1, lambda val, boi, bof: int.from_bytes(val,byteorder=boi,signed=True )),
  "uchar"  : (1, lambda val, boi, bof: int.from_bytes(val,byteorder=boi,signed=False)),
  "short"  : (2, lambda val, boi, bof: int.from_bytes(val,byteorder=boi,signed=True )),
  "ushort" : (2, lambda val, boi, bof: int.from_bytes(val,byteorder=boi,signed=False)),
  "int"    : (4, lambda val, boi, bof: int.from_bytes(val,byteorder=boi,signed=True )),
  "uint"   : (4, lambda val, boi, bof: int.from_bytes(val,byteorder=boi,signed=False)),
  "float"  : (4, lambda val, boi, bof: struct.unpack(bof,val)[0]),
  "double" : (8, lambda val, boi, bof: struct.unpack(bof,val)[0]),
  #           ^ = size (bytes)
  #              ^------------------------------------------------------------------^ = the "python function that does that"
}

def _lBinaryParse(dtype,body):
  match parseConfigurations.get(dtype,None):
    case (size,converter):
      return converter(body.read(size),boi = "little", bof = "<f") # ByteOrderInteger | ByteOrderFloat lol
    case None:
      _invalid("type",dtype,"https://paulbourke.net/dataformats/ply/")
  
def _bBinaryParse(dtype,body):
  match parseConfigurations.get(dtype,None):
    case (size,converter):
      return converter(body.read(size), boi = "big", bof = ">f")
    case None:
      _invalid("type",dtype,"https://paulbourke.net/dataformats/ply/")

def _parse_header(f):
  # check file type
  line_arr = _nextLine(f)
  if line_arr != ["ply"]:
    _invalid("file",line_arr[0] if len(line_arr) > 0 else None,"ply")
  
  # parse data format
  parser = None
  match _nextLine(f):
    case ["format","ascii",_]:
      parser = _asciiParse
    case ["format","binary_little_endian",_]:
      parser = _lBinaryParse
    case ["format","binary_big_endian",_]:
      parser = _bBinaryParse
    case i:
      _invalid("format", " ".join(i), "format ascii|binary_little_endian|binary_big_endian 1.0")

  # the reverse input list technique (learned to do this when I tried to implement CLI -a <values> flag thingy)
  reverse_header_list_list = []
  while f is not None:
    match _nextLine(f):
      case ["end_header"]:
        reverse_header_list_list.reverse()
        break
      case ["comment",*_]:
        continue
      case ["property", *_] | ["element", *_] as l:
        reverse_header_list_list.append(l)
      case i:
        _invalid("header declaration"," ".join(i),"property ...|element ...")
  
  # parse header content
  file_layout = []
  lazyParsing = lambda body, **kwargs: kwargs
  for line in reverse_header_list_list:
    match line:
      case ["property", dtype, name]:
        lazyParsing = lambda body,inner=lazyParsing,dt = dtype, n = name, **kwargs:\
          inner(body, **{n: parser(dt,body)},**kwargs)
      case ["property", "list", ctype, dtype, name]:
        parseIndices = lambda body,inner=lazyParsing,dt = dtype, n = name, count = 0,**kwargs:\
          inner(body, **{n: [parser(dt,body) for _ in range(count)]},**kwargs)
        lazyParsing = lambda body,inner=parseIndices,ct = ctype, **kwargs:\
          inner(body, count = parser(ct,body),**kwargs)
      case ["element","vertex",count]:
        file_layout.append(lambda data, hasNormal, hasUv, body, lp=lazyParsing, c=int(count): _elementVertex(data, hasNormal, hasUv, body, lp, c))
        lazyParsing = lambda body, **kwargs: kwargs
      case ["element","face",count]:
        file_layout.append(lambda data, hasNormal, hasUv, body, lp=lazyParsing, c=int(count): _elementFace(data, hasNormal, hasUv, body, lp, c))
        lazyParsing = lambda body, **kwargs: kwargs
      case ["element",name,count]:
        file_layout.append(lambda data, hasNormal, hasUv, body, lp=lazyParsing, c=int(count), n = name: _elementBase(data, hasNormal, hasUv, body, lp, c, n))
        lazyParsing = lambda body, **kwargs: kwargs
  file_layout.reverse()
  return file_layout

def _parse_body(body,file_layout,data):
  hasNormal = hasUv = True
  for e in file_layout:
    hasNormal,hasUv = e(data,hasNormal,hasUv,body)
  return hasNormal, hasUv

def parse(path):
  data = tools.dataStructure()

  file_path = Path(path)
  if file_path.exists(): 
    with open(file_path, "rb") as f:
      logger.debug("Parsing header")
      file_layout = _parse_header(f)
      logger.debug("Parsing body")
      hasNormal, hasUv = _parse_body(f, file_layout, data)
    if not hasUv:
      data["uvs"] = []
    tools.dataToNumpyArray(data)
    if not hasNormal:
      tools.vertexNeighborNormals(data)
    tools.dataToNumpyArray(data)
  else:
    _invalid("file path", path, "a file path that exists")
  return data

if __name__ == "__main__":
  path = "inputs/ply/Patchwork chair.ply"
  data = parse(path)
  print(
    len(data["vertices" ]),
    len(data["indices"  ]),
    # len(data["uvs"      ]),
    len(data["mat_ids"  ]),
    len(data["normals"  ]),
    len(data["materials"]),
  )
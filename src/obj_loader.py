from OpenGL import GL
import numpy as np
import os
from pathlib import Path
from src.shape_generators import tools

import logging

logger = logging.getLogger(__name__)


def parseMaterials(path):
  materials = {}
  """
  {
    currentMat: {
      "color": [1,1,1],
      "file" :  str,
      "id"   :  int
    }
  }
  """
  currentMat = None
  file_path = Path(path)
  if file_path.exists():
    file = file_path.read_text()
    for line in file.split("\n"):
      string = line.strip()
      arr = string.split(" ")
      match arr[0]:
        case "newmtl":
          currentMat = arr[1]
          materials[currentMat] = {"color": [1.0, 1.0, 1.0], "file": None, "id": len(materials.keys)}
        case "Kd":
          materials[currentMat]["color"] = [float(arr[1]), float(arr[2]), float(arr[3])]
        case "map_Kd":
          textureFilePath = " ".join(line.strip().split(" ")[1:])
          materials[currentMat]["file"] = textureFilePath
          # do sth with os.path.dirname(path) + f"/{textureFilePath}"
  return materials


def resolve(idx, n):
  """OBJ index
  positive: index starts at
  negative: relative position
  empty: None"""
  if not idx:
    return None
  i = int(idx)
  if i < 0:
    print("aaaaa")
  return i - 1 if i > 0 else n + i


def parseFile(path):
  obj = {
    "v": [],
    "vt": [],
    "vn": [],
    "f": [],
  }
  logger.debug('parsing "%s" file', path)

  data = tools.dataStructure()

  verticesCount = 0
  hasUv = True
  hasNormal = True
  tripletHashmap = {}

  file_path = Path(path)
  if file_path.exists():
    file = file_path.read_text()
    vNone  = None 
    vtNone = None 
    vnNone = None 
    materials = {}
    currentMat = None
    for line in file.split("\n"):
      string = " ".join(line.strip().split())
      arr = string.split(" ")
      match arr[0]:
        case "mtllib":
          matFile = " ".join(line.strip().split(" ")[1:])
          materials = parseMaterials(os.path.dirname(path) + f"/{matFile}")
        case "usemtl":
          currentMat = arr[1]
        case "v":
          obj["v"].append([float(i) for i in arr[1:]])
          if vNone is None:
            vNone = [0.0 for i in obj["v"][0]]
        case "vt":
          obj["vt"].append([float(i) for i in arr[1:3]]+[-1])
          if vtNone is None:
            vtNone = [0.0 for i in obj["vt"][0]]
        case "vn":
          obj["vn"].append([float(i) for i in arr[1:]])
          if vnNone is None:
            vnNone = [0.0 for i in obj["vn"][0]]
        case "f":
          faceCorners = arr[1:]

          if len(faceCorners) < 3:
            continue

          corners = [faceCorners[0], faceCorners[1], faceCorners[2]]
          
          for i in range(3, len(faceCorners)):
            corners += [faceCorners[0], faceCorners[i - 1], faceCorners[i]]
          for corner in corners:
            # resolve relative indices now, so the hashmap key is unambiguous
            parts = (corner.split("/") + ["", ""])[:3]
            vi = resolve(parts[0], len(obj["v" ]))
            ti = resolve(parts[1], len(obj["vt"]))
            ni = resolve(parts[2], len(obj["vn"]))
            cacheKey = (vi, ti, ni, currentMat)

            index = tripletHashmap.get(cacheKey)
            matterial = materials.get(currentMat, {})
            if index is None:
              data["vertices"].append(obj["v"][vi])
              data["colors"].append(matterial.get("color", [1.0, 1.0, 1.0]))

              # always append something, so all arrays stay the same length
              if ti is None or not hasUv:
                # data["uvs"].append(vtNone)
                hasUv = False
              else:
                uv = obj["vt"][ti]
                uv[2] = 0.0 if matterial.get("file", None) is None else matterial.get("id", -1)
                data["uvs"].append(uv)

              if ni is None or not hasNormal:
                # data["normals"].append(vnNone)
                hasNormal = False
              else:
                data["normals"].append(obj["vn"][ni])

              index = tripletHashmap[cacheKey] = verticesCount
              verticesCount += 1

            data["indices"].append(index)
        case "#":
          continue
        case _:
          continue

  # partial UVs/normals are unusable
  if not hasUv:
    data["uvs"] = []
  logger.debug("parsing finished")
  tools.dataToNumpyArray(data)
  
  if not hasNormal:
    tools.vertexNeighborNormals(data)
  # temp override default texture mapping of colors            vvvvvvvvvvvvvvvvvvvvvvvvvvvvvvv
  # tools.normalColoring(data) if data["colors"] is None == 0 or data["colors"].shape[
  #   1
  # ] != 3 else None
  tools.dataToNumpyArray(data)
  return data


def _parseFace(arr):
  if len(arr) == 4:
    arrarr = ()
    return arrarr
  else:
    return None


# def _parseLineStrip(arr):
#   if len(arr) > 2:
#     arrarr = list(map(lambda e: int(e), arr[1:]))
#     return arrarr
#   else:
#     return None


# def objToPipelineable(obj):
#   res = {
#     # "vertices": [],                # : np.array((n, 3))
#     # "indices": [],                 # (optional): np.array((n)) if ommited, will be picking k-tuples from the vertices array where k is the size of primitive (eg 3 for triangles)
#     # "colors": [],                  # : np.array((n, 3)) each component must be in [0, 1]
#     # "normals": [],                 # : np.array((n, 3))
#     "mode": GL.GL_TRIANGLES  # : GL mode, indicating the rendering mode (eg: GL\_TRIANGLES, GL\_TRIANGL_STRIP, ...)
#   }
#   # List comprehension is my passion
#   res["vertices"] = np.array(obj["v"], dtype=np.float32) if obj["v"] is not None else []
#   res["indices"] = (
#     np.array([f[0][i] for f in obj["f"] for i in range(3) ], dtype=np.uint32)
#     if obj["f"] is not None
#     else []
#   )
#   res["colors"] = (
#     np.array([[(v[0]*500)%1000/1000,(v[1]*500)%1000/1000,(v[2]*500)%1000/1000] for v in obj["v"]], dtype=np.float32)
#     if obj["v"] is not None
#     else []
#   )
#   res["normals"] = (
#     np.array([[0, 0, 0] for v in obj["v"]], dtype=np.float32) if obj["v"] is not None else []
#   )

#   return res


def objToFile(obj, filename="object.obj"):
  with open(filename, "w", encoding="utf-8") as file:
    file.writelines([f"v {v[0]} {v[1]} {v[2]}\n" for v in obj["v"]])
    file.writelines([f"f {f[0][0] + 1} {f[0][1] + 1} {f[0][2] + 1}\n" for f in obj["f"]])

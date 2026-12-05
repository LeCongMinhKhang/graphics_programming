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
  [
    {
    "Ka": np.array((3)) or file_path,
    "Kd": np.array((3)) or file_path,
    "Ks": np.array((3)) or file_path,
    "Ns": float ,
    }
  ]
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
          materials[currentMat] = {
            "id": len(materials.keys()) + 1,
            "data": {
            "Ka": [1.0,1.0,1.0],
            "Kd": [1.0,1.0,1.0],
            "Ks": [1.0,1.0,1.0],
            "Ns": 1,
            }, 
          }
        case "Ns":
          materials[currentMat]["data"]["Ns"] = float(arr[1])
        case a if a in ["Ka","Kd","Ks"]:
          materials[currentMat]["data"][a] = [float(arr[1]), float(arr[2]), float(arr[3])]
        case a if a in ["map_Ka","map_Kd","map_Ks"]:
          textureFilePath = " ".join(line.strip().split(" ")[1:])
          materials[currentMat]["data"][a[-2:]] = textureFilePath
        case _:
          continue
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
              data["mat_ids"].append(matterial.get("id",0))

              # scorched earth
              if ti is None or not hasUv:
                hasUv = False
              else:
                data["uvs"].append(obj["vt"][ti])

              if ni is None or not hasNormal:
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

  logger.debug("parsing finished")

  # Importing the parsed materials to the data  (remember to PREPEND a "Material 0" default fall back material)
  for i in range(1, len(materials.keys()) + 1):
    for _ , v in materials:
      if v["id"] == i: data["materials"].append(v["data"])

  # partial UVs/normals are unusable
  if not hasUv:
    data["uvs"] = []
  tools.dataToNumpyArray(data)
  
  if not hasNormal:
    tools.vertexNeighborNormals(data)
  tools.dataToNumpyArray(data)
  return data

def objToFile(obj, filename="object.obj"):
  with open(filename, "w", encoding="utf-8") as file:
    file.writelines([f"v {v[0]} {v[1]} {v[2]}\n" for v in obj["v"]])
    file.writelines([f"f {f[0][0] + 1} {f[0][1] + 1} {f[0][2] + 1}\n" for f in obj["f"]])

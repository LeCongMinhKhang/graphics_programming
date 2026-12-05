from numpy import pi, sin, cos
import numpy as np
from OpenGL import GL
import logging

logger = logging.getLogger(__name__)


def dataStructure():
  return {
    "vertices": [],  # : np.array((n, 3))
    "indices": [],  # (optional): np.array((n)) if ommited, will be picking k-tuples from the vertices array where k is the size of primitive (eg 3 for triangles)
    "normals": [],  # : np.array((n, 3))
    "uvs": [],  # : np.array((n, 2)) each component must be in [0, 1]
    "colors": [],  # : np.array((n, 3)) each component must be in [0, 1]
    "mat_ids": [],
    "materials": [],
    "gl_mode": GL.GL_TRIANGLES,  # : GL mode, indicating the rendering mode (eg: GL\_TRIANGLES, GL\_TRIANGL_STRIP, ...)
  }


"""
materials = [
  {
  "Ka": np.array((3)) or file_path,
  "Kd": np.array((3)) or file_path,
  "Ks": np.array((3)) or file_path,
  "Ns": float ,
  }
]
"""


def dataToNumpyArray(data):
  if not isinstance(data["vertices"], np.ndarray):
    data["vertices"] = np.array(data["vertices"], dtype=np.float32)
  if not isinstance(data["indices"], np.ndarray):
    data["indices"] = np.array(data["indices"], dtype=np.uint32)
  if not isinstance(data["uvs"], np.ndarray):
    data["uvs"] = np.array(data["uvs"], dtype=np.float32) if data["uvs"] else None
  if not isinstance(data["mat_ids"], np.ndarray):
    data["mat_ids"] = np.array(data["mat_ids"], dtype=np.uint32)
  if not isinstance(data["normals"], np.ndarray):
    data["normals"] = np.array(data["normals"], dtype=np.float32)
  if not isinstance(data["colors"], np.ndarray):
    data["colors"] = np.array(data["colors"], dtype=np.float32)

  def standardizeMaterial(input):
    return {
      "Ka": input["Ka"] if isinstance(input["Ka"], str) else np.array(input["Ka"], dtype=np.float32) ,
      "Kd": input["Kd"] if isinstance(input["Kd"], str) else np.array(input["Kd"], dtype=np.float32) ,
      "Ks": input["Ks"] if isinstance(input["Ks"], str) else np.array(input["Ks"], dtype=np.float32) ,
      "Ns": np.float32(input["Ns"])                 ,
    }

  if data["materials"] is None or len(data["materials"]) == 0:
    data["materials"] = None
  else:
    data["materials"] = [standardizeMaterial(i) for i in data["materials"]]


def quads2triangles(listOfQuads):
  #      0.----.3
  #       |\   |
  #       | \  |
  #       |  \ |
  #       |   \|
  #      1'----'2
  # quad = [0,1,2,3]
  res = []
  for quad in listOfQuads:
    res.append(quad[0])
    res.append(quad[1])
    res.append(quad[2])
    res.append(quad[0])
    res.append(quad[2])
    res.append(quad[3])
  return res


# UV-Slicer ############################################
def getUvSide(data, isTheSame, seamVertices, common, withGroups=None):
  debug = {}
  debug["seamVertices"] = seamVertices
  debug["common"] = common
  for v in seamVertices:
    candidateSides = isTheSame[v].keys()
    for cSide in candidateSides:
      debug[cSide] = {}
      if withGroups is not None:
        edgesOfSide = withGroups[cSide]["v"]
        debug[cSide]["edgesOfSide"] = edgesOfSide
        if isinstance(common[0], tuple):
          howMany = len(list(filter(lambda c: c in edgesOfSide, common)))
          debug[cSide]["howMany"] = howMany
          if howMany > 0:
            return cSide
        else:
          edgesOfSide = withGroups[cSide]["v"]
          howMany = len(
            list(
              filter(
                lambda c: c in [list(i)[j] for i in edgesOfSide for j in range(len(i))], common
              )
            )
          )
          debug[cSide]["howMany"] = howMany
          if howMany >= len(common):
            return cSide
      else:
        for i in range(data["indices"].shape[0]):
          if isTheSame[v][cSide] == data["indices"][i]:
            howMany = len(
              list(filter(lambda c: c in data["indices"][(i // 3) * 3 : (i // 3) * 3 + 3], common))
            )
            if howMany == len(common):
              return cSide
  logger.error("Can't find the side you want")
  exit(1)


def uvSlicer(data, seams, debug=False, withGroups=False):
  def assignSideToFaces(facesI):
    nonlocal indices, groups, fullSeam, seam2
    for i in facesI:
      triangle = indices[i : i + 3]
      triangle2 = [{triangle[v], triangle[(v + 1) % 3]} for v in range(3)]
      nonSeam = [e for e in triangle2 if e not in seam2]
      if groups == []:
        groups.append(
          {
            "v": nonSeam,
            "f": {
              i,
            },
          }
        )
      else:
        isPartOf = []
        for g in range(len(groups)):
          if [e for e in triangle2 if e in groups[g]["v"]] != []:
            isPartOf.append(g)

        if isPartOf == []:
          groups.append(
            {
              "v": nonSeam,
              "f": {
                i,
              },
            }
          )
        else:
          goTo = isPartOf[0]
          other = isPartOf[1:]
          [groups[goTo]["v"].append(v) for v in nonSeam if v not in groups[goTo]["v"]]
          groups[goTo]["f"].add(i)

          [
            [groups[goTo]["v"].append(v) for v in groups[o]["v"] if v not in groups[goTo]["v"]]
            for o in other
          ]
          [[groups[goTo]["f"].add(f) for f in groups[o]["f"]] for o in other]
          groups = [groups[g] for g in range(len(groups)) if g not in other]
      # # logger.debug(triangle)
      # if groups == []:
      #   newNonSeam = list(filter(lambda e: e not in fullSeam,triangle))
      #   groups.append({"v": newNonSeam,"f": {i,}})
      # else:
      #   isPartOf=[]
      #   newNonSeam = list(filter(lambda e: e not in fullSeam,triangle))
      #   match len(newNonSeam):
      #     case 2:
      #       for g in range(len(groups)):
      #         if len(list(filter(lambda e: e not in groups[g]["v"],triangle))) < 3:
      #           isPartOf.append(g)
      #     case 0 | 1:
      #       newMaybeSeamEdge = [{triangle[v],triangle[(v+1)%3]} for v in range(len(triangle)) if triangle[v] not in newNonSeam and triangle[(v+1)%3] not in newNonSeam]
      #       newNonSeamEdge = [e for e in newMaybeSeamEdge if e not in seam2]
      #       newNonSeam += newNonSeamEdge
      #       print("newNonSeamEdge",newNonSeamEdge,triangle) if newNonSeamEdge == [] else None
      #       for g in range(len(groups)):
      #         if [e for e in triangle if e in groups[g]["v"]] != []\
      #         or [e for e in newNonSeamEdge if e in groups[g]["v"]] != []:
      #           isPartOf.append(g)

      #   print(isPartOf)
      #   if isPartOf == []:
      #     groups.append({"v": newNonSeam,"f": {i,}})
      #   else:
      #     goTo = isPartOf[0]
      #     other = isPartOf[1:]
      #     [groups[goTo]["v"].append(v) if v not in fullSeam and v not in groups[goTo]["v"] else None for v in triangle ]
      #     groups[goTo]["f"].add(i)

      #     [[groups[goTo]["v"].append(v) if v not in groups[goTo]["v"] else None for v in groups[o]["v"]] for o in other ]
      #     [[groups[goTo]["f"].add(f) for f in groups[o]["f"]] for o in other ]
      #     for o in other: groups[o]["v"] = {}
      #     groups = [g for g in groups if len(g["v"])>0]

  def makeFaceVerticesCopy(g, longest):
    nonlocal vertices, normals, mat_ids, indices, splits, groups, plannedRedirection, isTheSame
    faces = {i for i in groups[g]["f"]}
    toBeCopied = [indices[i + j] for j in range(3) for i in faces if indices[i + j] in splits]

    indexOfCopy = len(vertices)
    conversion = {}
    if g != longest:
      for tbc in toBeCopied:
        conversion[tbc] = len(vertices)
        vertices.append(
          [
            vertices[tbc][0] + (0.1 * g + 0.05) * 0.1 * normals[tbc][0],
            vertices[tbc][1] + (0.1 * g + 0.05) * 0.1 * normals[tbc][1],
            vertices[tbc][2] + (0.1 * g + 0.05) * 0.1 * normals[tbc][2],
          ]
          if debug
          else vertices[tbc]
        )
        normals.append(normals[tbc]) if normals != [] else None
        mat_ids.append(mat_ids[tbc]) if mat_ids != [] else None

    groupsCount = len(groups)
    budget = 1 / groupsCount
    curr = g / groupsCount
    rgb = [0.0, 0.0, 0.0]
    channelStart = int(curr * 3)
    rgb[(channelStart) % 3] = min((curr + budget - channelStart / 3) / budget, 1)
    rgb[(channelStart + 1) % 3] = min(max(curr + budget - channelStart / 3 - 1 / 3, 0) / budget, 1)
    rgb[(channelStart + 2) % 3] = min(max(curr + budget - channelStart / 3 - 2 / 3, 0) / budget, 1)
    # if debug: print("rgb", g, rgb)

    for f in groups[g]["f"]:
      for v in range(3):
        try:
          offset = toBeCopied.index(indices[f + v])
          if g != longest:
            plannedRedirection[f + v] = indexOfCopy + offset

          if isTheSame.get(indices[f + v], None) == None:
            isTheSame[indices[f + v]] = {}
          isTheSame[indices[f + v]][g] = indexOfCopy + offset if g != longest else indices[f + v]

        except ValueError:
          continue

  indices = data["indices"].tolist() if isinstance(data["indices"], np.ndarray) else data["indices"]
  vertices = (
    data["vertices"].tolist() if isinstance(data["vertices"], np.ndarray) else data["vertices"]
  )
  normals = data["normals"].tolist() if isinstance(data["normals"], np.ndarray) else data["normals"]
  mat_ids = data["mat_ids"].tolist() if isinstance(data["mat_ids"], np.ndarray) else data["mat_ids"]

  splits = []
  fullSeam = []
  seam2 = []
  plannedRedirection = {}
  isTheSame = {}
  for seam in seams:
    if seam["splits"] is None or len(seam["splits"]) == 0:
      continue

    if seam.get("tears", None) is None:
      seam["tears"] = [None, None]
    # tears  = [expandToIncludeTheSame([i]) for i in seam["tears"]]
    # splits = expandToIncludeTheSame(seam["splits"])
    splits += seam["splits"]
    tearSplitsTear = [seam["tears"][0]] + seam["splits"] + [seam["tears"][1]]
    fullSeam += tearSplitsTear
    seam2 += [{tearSplitsTear[i], tearSplitsTear[i + 1]} for i in range(len(tearSplitsTear) - 1)]
    for t in seam["tears"]:
      if t is not None and debug:
        mat_ids[t] = 0

  groups = []

  # segregation
  for v in splits:
    facesConnectedToV = [i // 3 * 3 for i in range(len(indices)) if v == indices[i]]
    assignSideToFaces(facesConnectedToV)

  # decide seam relocation
  longest = 0
  for i in range(1, len(groups)):
    if len(groups[i]["f"]) > len(groups[i - 1]["f"]):
      longest = i
  # [print(len(g["f"])) for g in groups]
  # notLongest = [i for i in range(len(groups)) if i != longest]
  for g in range(len(groups)):
    makeFaceVerticesCopy(g, longest)
  # apply Cleave
  for k, v in plannedRedirection.items():
    indices[k] = v
  data["vertices"] = vertices
  data["normals"] = normals
  data["mat_ids"] = mat_ids
  data["indices"] = indices
  dataToNumpyArray(data)
  if withGroups:
    return isTheSame, groups
  return isTheSame


# n-gon generators #####################################
def star_ngonGenerator(n, size, size_inner, z):
  data = dataStructure()

  vertices = np.zeros((2 * n, 3), dtype=np.float32)
  for i in range(0, 2 * n, 2):
    theta = i * pi / n
    alpha = theta + pi / n
    vertices[i][0], vertices[i][1], vertices[i][2] = (
      cos(theta) * size_inner,
      sin(theta) * size_inner,
      z,
    )
    vertices[i + 1][0], vertices[i + 1][1], vertices[i + 1][2] = (
      cos(alpha) * size,
      sin(alpha) * size,
      z,
    )
  data["vertices"] = vertices

  for i in range(0, 2 * n, 2):
    data["indices"].append(i)
    data["indices"].append(i + 1)
    data["indices"].append((i + 2) % (2 * n))
  for i in range(1, n - 1):
    data["indices"].append(0)
    data["indices"].append(2 * i % (2 * n))
    data["indices"].append(2 * (i + 1) % (2 * n))

  return data


def ngon_ngonGenerator(n, size, w_multiplier, z):
  data = dataStructure()
  vertices = np.zeros((n, 3), dtype=np.float32)
  for i in range(n):
    theta = i * 2 * pi / n
    vertices[i][0], vertices[i][1], vertices[i][2] = (
      cos(theta) * size * w_multiplier,
      sin(theta) * size,
      z,
    )
  data["vertices"] = vertices

  for i in range(1, n - 1):
    data["indices"].append(0)
    data["indices"].append(i)
    data["indices"].append(i + 1)

  return data


def simple_ngonGenerator(n, size, z):
  res = []
  for i in range(n):
    theta = i * 2 * pi / n
    res.append([cos(theta) * size, sin(theta) * size, z])
  return res


# colorings ###################################
def normalColoring(data, **kwargs):
  data["colors"] = (data["normals"] / 2 + 0.5).astype(np.float32)
  return data


def positionalColoring(data, **kwargs):
  vertices = (
    data["vertices"]
    if (np.max(data["vertices"], axis=0) - np.min(data["vertices"], axis=0))[2] != 0
    else data["vertices"][:, :3]
  )
  colors = (vertices - np.min(vertices, axis=0)) / (
    np.max(vertices, axis=0) - np.min(vertices, axis=0)
  )
  print(vertices.shape, colors.shape)
  data["colors"] = colors
  return data


def moduloColoring(data, **kwargs):
  colors = data["vertices"] * 500 % 1000 / 1000
  data["colors"] = colors


def hexColoring(data, hexa=0xFF69FF, **kwargs):
  red = float(((hexa & 0xFF0000) >> 16) / 0xFF)
  green = float(((hexa & 0x00FF00) >> 8) / 0xFF)
  blue = float(((hexa & 0x0000FF) >> 0) / 0xFF)
  col = [red, green, blue]
  data["colors"] = [col for _ in range(len(data["vertices"]))]
  # newMaterial(data, red, green, blue)
  # data["mat_ids"] = np.full(len(data["vertices"]), len(data["materials"]) - 1, dtype=np.uint32)


def newMaterial(data, r, g, b):
  if data.get("materials") is None:
    data["materials"] = []
  data["materials"].append(
    {
      "Ka": [1.0] * 3,
      "Kd": [r, g, b],
      "Ks": [1.0] * 3,
      "Ns": 1.0,
    }
  )


def chooseColoring(mode, **kwargs):
  match mode:
    case "position":
      return positionalColoring
    case "normal":
      return normalColoring
    case "modulo":
      return moduloColoring
    case "hex":
      return hexColoring
    case _:
      return positionalColoring


import time

probe = {}


def probe_(id):
  global probe
  probe[id] = probe.get(id, 0.0) - time.perf_counter()


def _probe(id):
  global probe
  probe[id] = probe.get(id, 0.0) + time.perf_counter()


def resetProbe(id=None):
  global probe
  if id is None:
    probe = {}
  else:
    probe.pop(id, None)


# vertex normals ###################################
def vertexNeighborNormals(data):
  resetProbe()
  normals = np.zeros_like(data["vertices"])
  indices = data["indices"]
  vertices = data["vertices"]
  total = len(indices)
  logger.debug(f"Computing {total} vertex normals")

  def fastCross(c, d):
    e = np.zeros_like(c)
    e[0] = c[1] * d[2] - c[2] * d[1]
    e[1] = c[2] * d[0] - c[0] * d[2]
    e[2] = c[0] * d[1] - c[1] * d[0]
    return e

  onePercent = max(total // 100, 10_000)
  for i in range(0, total, 3):
    if i % onePercent == 0:
      print(f"  {i}/{total}", end="\r")
    # probe_("uncross")
    v0, v1, v2 = indices[i], indices[i + 1], indices[i + 2]
    v00, v11, v22 = vertices[v0], vertices[v1], vertices[v2]
    d0 = v11 - v00
    d1 = v22 - v00
    # _probe("uncross")

    # probe_("cross")
    no = fastCross(d0, d1)
    no = no / np.linalg.norm(no)
    normals[v0] += no
    normals[v1] += no
    normals[v2] += no
    # _probe("cross")
  print()

  logger.debug("Normalizing normals")
  normals = normals / np.linalg.norm(normals, axis=1)[:, np.newaxis]
  logger.debug("Done normals")
  # print(f"normal time: {probe["uncross"]:.10} {probe["cross"]:.10}")
  data["normals"] = normals


#import "@preview/tablex:0.0.9": hlinex, tablex, vlinex // optional, for fancier tables
#import "@preview/datify:1.0.1": custom-date-format

#let coursename = "Computer Graphics"
#let reporttype = "Progress Report"
#let report-title = "Assignement 2"
#let advisor = "Trần Thị Ngọc Trâm"
#let students = (
  ("Lê Công Minh Khang", "2252295"),
  ("Philippe Belda", "2660010"),
)

// Cover page
#let cover-page() = {
  set page(numbering: none)
  set align(center)

  text(size: 1em)[
    #upper[VIETNAM NATIONAL UNIVERSITY HO CHI MINH CITY] \
    #upper[HO CHI MINH CITY UNIVERSITY OF TECHNOLOGY ] \
    #upper[Faculty of Computer Science and Engineering] \
  ]

  v(2em)
  image("images/hcmut-logo.webp", width: 5cm)

  v(2em)
  text(size: 1.3em, weight: "bold")[#coursename]

  v(0.5em)
  line(length: 80%)
  v(2em)

  text(size: 1.3em, weight: "bold")[#reporttype]
  v(1em)
  text(size: 2em, weight: "bold")[#report-title]

  line(length: 80%, stroke: .12em)
  v(2em)

  align(left)[
    #set align(center)
    #table(
      columns: 3,
      stroke: none,
      column-gutter: 1em,
      align: left,
      [Advisor(s):], [#advisor], [],
      ..students
        .enumerate()
        .map(((i, s)) => (
          if i == 0 [Student(s)] else [],
          s.at(0),
          s.at(1),
        ))
        .flatten(),
    )
  ]

  v(1fr)
  upper[Ho Chi Minh City,
    #custom-date-format(
      datetime.today(),
      pattern: "dd MMMM yyyy",
      lang: "en",
    )]
  v(1fr)
  pagebreak()
}

// General page / text setup
#let conf(doc) = {
  set document(title: report-title)
  set page(
    paper: "a4",
    margin: (top: 2.5cm, bottom: 2.5cm, left: 3cm, right: 2cm),
    numbering: "1",
    footer: context {
      set align(center)
      set text(size: .9em)
      [
        #coursename #h(1fr) Page #counter(page).get().first() / #counter(page).final().first()
      ]
    },
  )
  set text(font: "New Computer Modern", size: 12pt, lang: "en")
  set heading(numbering: "I.1.")
  set par(justify: true)

  set figure(numbering: "1a")

  doc
}

#show: conf

#let crop(path) = align(center, box(clip: true, width: 100%, height: auto, align(left, image(
  path,
  width: 180%,
))))

#cover-page()
#outline(title: "Table of Contents", depth: 3, indent: auto)
#pagebreak()

= Introduction
// presentation of the project
#figure(
  image("images/gui.png", width: 100%),
  caption: [Application at startup],
)
This project aims to provide an application displaying 3D objects using the OpenGL pipeline. The user can interact with a graphical interface to chose which objects are displayed. In particular, basic 2D and 3D objects are defined by default.
This application can also be used to visualize atoms following the Bohr model and some simple molecules.

To allow the user to further build on the existing project, we provide an interface for the user to create their own scenes (see @scenes). A scene is defined as a collection of objects and lights. The user has the ability to modify the aspect of the objects by changing the lighting program used, as well as the materials used in the scenes.

From these scenes, the user can use the different rendering modes to build ground truth datasets for various computer vision tasks, even exporting to COCO format.

= User manual, features

The application can be run by executing the command `python3 main.py` at the project root. Once this command is ran, a window appear, composed of 2 panels.
- Left is the GL display, where the 3D scene is rendered. At startup, it is empty with the help popup displayed indicating the key bindings.
- Right is the control panel, where the user can modify the scenes parameters and rendering modes.

*Scenes*:\
The first 4 rows allow the user to chose which scene to display.
The first 3 give the default scenes.
#table(
  columns: 3,
  [*Atoms*], [*Molecules*], [*Basic Shapes*],
  [Atoms from Hydrogen (1 proton) to Oganesson (118 protons). Displayed following the Bohr model.],
  [Basic molecules ($H_2O$, $C O_2$), displayed with colored spheres for atoms and cylinders to represent bonds.],
  [#underline[2D]: triangle, rectangle, pentagon, regular hexagon, circle, ellipse, trapezoid, star, arrow. \
    #underline[3D]: cube, sphere, cylinder, cone, truncated cone, tetrahedron, torus, prism, mathematical surface],
)
The last scene row defines custom scenes. This category will contained every user-defined scene. Some scenes are provided by default as examples.

When the "file" scene of the Custom category is selected, it opens a new box where the user can enter a file path towards an `.obj` or `.ply` file. Once the path is entered, the user must press the Enter key to validate, then the object loaded will be displayed.

*Lighting*:\
This application defines several programs that are tasked to transform the objects to the screen space. The program actually used to render the scene can be selected Each program will alter the way the objects are displayed on the final screen.
#table(
  columns: 2,
  [*Program*], [*Description*],
  [flat], [Apply the color of the first vertex of the face to the whole face.],
  [interpolation], [Apply the color on each vertex of the faces, and interpolate for fragments between face vertices.],
  [phong],
  [Apply the Phong shading algorithm to the scene.\ Materials are used on each object to define the specific parameters ($K_"ambient"$, $K_"diffuse"$, $K_"specular"$, $N_"specular"$).],

  [blinn], [Apply the Phong-Blinn shading algorithm variant to the scene.],

  [goureaud], [Apply the Goureaud shading algorithm variant to the scene.],

  [unwrap],
  [Same as the "interpolation" shader, but the rotation value controls the visual unwrapping of the shape into texture (a linear interpolation between scene coordinates and uv coordinates).],
)

#emph[Note]: see @lighting for more details about the shading algorithms.\

Specific shading programs can be defined by the scenes, but will not be registered in the global selection #emph[Lighting]. These program options are only set at scene selection and cannot be activated after.

*Material*:\
The material section provides a choice of materials that will be applied to every object in the scene. Some scenes define a different material to each object (for example atom scenes have a metal or gold material for the spheres and a rubber material assigned to the rings). Be aware that selecting a material throuth the GUI will assign it to every object in the scene.

The default materials are: \
default, shiny, matte, rubber, metal, gold, copper, ceramic, glass, skin.

This parameter only applies paired with the "phong", "blinn" and "goureaud" shading programs.

*Number of lights*:\
This section changes the number of lights. Lights are defined by default and will override any scene-specific lights when changed. The lights are created in a circular shape (see code for more details). \

This parameter only applies paired with the "phong", "blinn" and "goureaud" shading programs.

*Wireframe*:\
This option toggles the wireframe view.
#grid(
  columns: 2,
  column-gutter: 1em,
  [#image("images/wireframe_off.png")], [ #image("images/wireframe_on.png")],
)

*Normal coloring*: \
This option toggles the normal coloring mode. When activated, mesh will be colored with surface normals.
#grid(
  columns: 2,
  column-gutter: 1em,
  [#image("images/texture_on.png")], [ #image("images/texture_off.png")],
)

*Back face culling*:\
This option toggles back face culling. When rendering a 3D scene, we may want to avoid rendering the faces pointing away from the camera because they are not likely to have been designed to be visible from this orientation. By doing so, we cut some calculations and reduce the computation time needed to calculate each frame.
#grid(
  columns: 2,
  column-gutter: 1em,
  [#image("images/culling_on.png")], [ #image("images/culling_off.png")],
)

*Rotation slider*:\
The rotation slider controls the rotation period of the scene around the origin. All objects will be affected by the rotation, but not the lights.

*Take screenshot:*\
This part of the control panel allow the user to capture a screenshot of the rendering panel and save it on the computer. The capture is triggered by the press of the "Save Image" button. The destination path of the screenshot can be modified thanks to the different fields below.

*Render mode:*\
This option allow the user to change the rendering mode of the scene among the available ones:
#table(
  columns: 2,
  [*Rendering mode*], [*Description*],
  [rgb], [Base rendering mode.],
  [depth], [Display the depth buffer.],
  [masks], [Apply a mask of a different color on each object of the scene.],
  [labels], ["rgb" render mode with labelled bounding boxes on each object of the scene.],
)

*Coco file path:*\
The file path to the `coco.json` file.

*Load Coco:*\
Loads to memory the Coco file into the memory (the one indicated in "Coco file path").

*Add to Coco:*\
Adds the current frame displayed on the rendering panel to the Coco dataset, in the same directory as the loaded Coco file (first the user has to initialize the database by clicking on "Load Coco" button).

*Performances*:\
In the top left corner of the application is displayed an frame per second (fps) counter. The higher this value is, the smoother the user will experience the displayed scene. The second value is the bottom 1% of the values over 100 values of fps collected. This gives a measure of the worst performances of the app and completes the mean measure of the fps value.

*Mouse interaction*:\
The user can interact with the right panel (configuration) by clicking and mouse scrolling. \
By left clicking and dragging on the left panel, the user can change the camera orientation on the scene.\
By right clicking and dragging on the left panel, the user can move the camera around the scene.\
By scrolling on the left panel, the user can zoom or dezoom the camera on the scene.


#underline[Note]: the detailed description of the key bindings shortcuts can be found in @keybindings.

= Software structure

The software has been structured to ensure modularity and concern separation.
The GUI module is tasked to set the scene informations (objects to be rendered, different parameter, ...). This module mainly defines the GUI elements with Tkinter, creating GL context and object caching in order to reuse similar objects between scenes.
Another module, named pipeline, is responsible for uploading data to GPU and drawing the scene selected.

In @struct_diagram is provided a more detailed diagram to better understand the sequence of operations and the responsibilities of each module.

#figure(
  image("images/software_structure.drawio.png", width: 100%),
  caption: [Diagram of the software structure],
) <struct_diagram>

Our application initializes with an empty scene, with no objects displayed. The user can then select one of the registered scenes. To allow better performances and a fluid user experience, objects from the different scenes are cached by the window manager module. This results in short waiting time when changing scenes. The process is detailed in @scene_select.
#figure(
  image("images/scene_select.drawio.png", width: 100%),
  caption: [Details of the scene selection],
) <scene_select>

== Objects
In this project, objects are defined by their attributes:
- mesh: a mesh composed of vertices, normals and colors, stored in a VAO (Vertex Array Object)
- program: the program used to render the object. A single program can be used to render several objects.
- uniforms: as the programs are shared between objects, an objects can redefine some uniforms of the program to adapt the rendering

During the rendering call, each object will select its associated shader program, and upload every uniform associated.
Some uniforms are shared between every object:
- `float iTime`: the time since the window opening, in seconds.
- `vec4 iMouse`: mouse info (xy: current if MLB down, zw: click).
- `vec2 iResolution`: the dimensions of the display window, in pixels.
- `bool iNormalDebug`: whether the normal coloring mode is enabled.

Some other uniforms are expected by the shader program, but specific to each object:
- `mat4 model`: the model matrix to place an object in the world
- `mat4 view`: the tranform matrix from world to camera view
- `mat4 projection`: the transform matrix from camera view to screen
- `vec3 view_pos`: the world position of the camera

And finally some uniforms are specific to each part of objects, the material uniforms:
- `sampler2D ka_map`: $K_a$ texture map
- `sampler2D kd_map`: $K_d$ texture map
- `sampler2D ks_map`: $K_s$ texture map
- `sampler2D ns_map`: $N_s$ texture map
- `vec3 ka_factor`: $K_a$ texture factor
- `vec3 kd_factor`: $K_d$ texture factor
- `vec3 ks_factor`: $K_s$ texture factor
- `float ns_factor`: $N_s$ texture factor
These are used for the Phong, Blinn and Goureaud shading, and define the material used by the object part.

== Scenes <scenes>
Scenes are a collection of objects. The objects positions in the world are changed thanks to the `model` matrix uniform.

All scenes are defined under the `./scenes/` directory. The applications proceeds to scan it at startup to discover the scenes.
The user can define its own scenes inside this directory, but sould not modify the `./scenes/default/` directory where are stored the default scenes (basic shapes, atoms and molecules).

To define a new scene, the user must declare a function named `scenes` that takes a `AppOgl` argument, and returns a dictionary of couples \<scene name, `Scene` instance\>. The `Scene` instances have their function `build_scene` overloaded, and this is where the definition of the scene takes place, with the functions provided by the `Scene` class.

#table(
  columns: 2,
  [*Function name*], [*Function effect*],
  [```python add_object(
    self,
    name: str,
    filePath: str = None,
    data_f: lambda: dict = None,
    label: str = None,
  )```],
  [Add an object of given name. If an object of this name is in memory and available, it is reused.
    - `name` is the name of the object
    - If `filePath` is provided, the file is parsed (must be an `.obj` file) and added to the scene. No caching is done on files.
    - If `data_f` is provided, the data used to create the object will be obtained from this function. #underline[Warning:] if an object is cached and available with the same name, this parameter will be ignored
    - If `label` is provided, the object will be labelled with this string (used in "labels" rendering mode).
  ],

  [```python update_object(
    self,
    obj_id,
    program_name=None,
    model_matrix=None,
    gl_mode=None,
    color_mode=None,
    static_uniforms=None,
    materials=None,
  )```],
  [Updates the data of the object of index `obj_id`. The user should use this function after `add_object` to ensure the object has the wanted properties: a cached object can have been reused, thus having modified properties differing from the default object.],

  [```python create_program(self,
    name,
    vert_shader=None,
    frag_shader=None,
  )```],
  [Creates a shader program named `name`. If `name` is a predefined shader program, no need to fill `vert_shader` and `frag_shader` paths. \ #underline[Note:] The predefined shader programs (flat, interpolation, phong and goureaud) will be automatically created, no need to call this function for them. \ Returns the id of this program.],

  [```python add_lights(
    self,
    nb_lights,
    uniforms=None,
  )```],
  [Add lights to the scene. Takes a list of `Light` class instances.],
)
The user can find examples on how to define scenes in the `./scenes/` directory.

== Shape Generators
All shape generators follows a similar process like the following graph, with commonly used algorthms and tools having slightly different applications.
#figure(
  image("images/shapeGen-full.svg", width: 100%),
  caption: [General shape generation flow],
)
=== Data format <data_format>

We chose to bundle object data for rendering under the form:
```python
data = {
  "vertices"   # np.array((n, 3))
  "indices"    # (optional): np.array((n)) if ommited, will be picking k-tuples from the vertices array where k is the size of primitive (eg 3 for triangles)
  "colors"     # np.array((n, 3)) each component must be in [0, 1]
  "uvs"        # np.array((n,2)) each component must be in [0,1]
  "normals":   # np.array((n, 3))
  "materials": # np.array((m,)) each component is a dict containing "Ka", "Kd", "Ks", "Ns"
  "gl_mode":   # GL mode, indicating the rendering mode (eg: GL\_TRIANGLES, GL\_TRIANGL_STRIP, ...)
}
```
All shape generators and `.ply`/`.obj`/`.mtl` files parsing outputs are converted to this format before being passed into the rendering pipeline:
- `vertices` and `indices` are generated/parsed per shape/file.
- `colors`:
  - from `.mtl` file parsing, for simplicity we only parse the materials' `Kd` field as flat vertex colors
  - from generators, we have a few modes useful for debugging/making scenes:
    - `hex`: pass in a hex value for RGB colors (ex. `0xff0000` will color the model red)
    - `normal`: taking in each vertex's 3 `normals` values as red green blue values, useful to aid in understanding the shape's surface
    - `position`: taking in each vertex's coordinate scaled such that the model size goes from [0,1] in the three axis as color.
    - `modulo`: taking in each vertex's coordinate arbritrarily multiplied, modulous-ed, and normalized to fit on [0,1] in the three axis as color. Early implementation for testing.
- `uvs`: asside from file parsing in and used as is, it is complicatedly generated and has a process we will go into later.
- `normals`: generated from `vertices` and `indices` using an algorithm
- `materials`: the list of materials used in the object
- `gl_mode`: depends on the data given (lines, triangles, strip, ...)

=== Obj files
The parsing of `.obj` files is implemented in the `src/obj_loader.py` file.

From the wiki, we can see that `.obj` files are text files with the syntax:
#figure(
  ```md
  <fieldtype> <field1> <field2> <etc..>
  v 0.123 0.234 0.345 1.0
  ...
  vt 0.500 1 [0]
  ...
  vn 0.707 0.000 0.707
  ...
  vp 0.310000 3.210000 2.100000
  ...
  f 1 2 3
  f 3/1 4/2 5/3
  f 6/4/1 3/5/3 7/6/5
  f 7//1 8//2 9//3
  f ...
  ```,
  caption: [Section of Wikipedia's obj file example https://en.wikipedia.org/wiki/Wavefront_.obj_file],
)
Things to note of is that this files contains `vertices`, `uvs`, `normals` with fields starting with `v`, `vt`, `vn`. Also `f` fields denotes `indices`, in the format of having multiple `v/vt/vn` field per vertex index that is in a face, with the indices being 1-indexed.
Colors are parsed from the `.mtl` files that denotes what material will be applied the next group of faces have. A limitation is that the materials are not applied, only the textures (the materials have to be defined manually).
The parsing goes as follows:
- We first parse `v`, `vt`, `vn` into a dictionary `fromFile`.
- For every index fields we can parse in an `f`, we check if that tripplet exists already in a dictionary `tripplets`:
  - if it already exists, we append the corresponding index to the output `indices`
  - otherwise, we append to the `vertices`, `uvs`, `normals`, and the currently set `colors` and take the newly appended position to store in `tripplets`, we append the index to the output `indices`
The result is a properly formated `data` object to be passed into the pipeline.

=== Ply files
The parsing of `.ply` files is implemented in the `src/ply_loader.py` file.

The parsing process can be separated in 2 steps:
- reading header
- reading mesh data

The header indicates the format of the data (ascii or binary, little or big endian ), as well as the structure of the lines. After reading the header, we already know the rest of the file length and data order.
The program then proceeds to read the body token by token thanks to the information of the header.

All the colled data is aggregated in the structure defined in @data_format and returned.

`.ply` file parsing is implemented in the `src/ply_interpreter.py` file.

From this blog post https://paulbourke.net/dataformats/ply/, we can see that `.ply` files are significantly more complex to parse,comprizing of 2 sections `header` and `body`:
#figure(
  ```md
  ply
  format ascii 1.0
  comment Mars model by Paul Bourke
  element vertex 259200
  property float x
  property float y
  property float z
  element face 516960
  property list uchar int vertex_indices
  end_header
  15081.5 -3.45644e+06 65.8061
  15081 -3.45659e+06 197.422
  15078.2 -3.45648e+06 329.009
  15075.4 -3.45663e+06 460.597
  15071.2 -3.4567e+06 592.148
  15065.6 -3.45674e+06 723.653
  15059.9 -3.457e+06 855.16
  15050.7 -3.45674e+06 986.473

       lots of vertices follow

  14541.2 3.33642e+06 -698.464
  14547.7 3.33663e+06 -571.58
  14551.5 3.33649e+06 -444.589
  14552.7 3.336e+06 -317.541
  14556.9 3.33645e+06 -190.56
  14558.7 3.33661e+06 -63.5247
  3 0 721 1
  3 721 0 720
  3 1 722 2
  3 722 1 721
  3 2 723 3
  3 723 2 722

       lots of triangular facets follow

  ```,
  caption: [Example ascii ply file https://paulbourke.net/dataformats/ply/example1.ply],
)
The header section denotes that this is a `ply` file, encoding format (`ascii`), elements (`vertex`, `face`) and element properties (`property ...`). What makes `.ply` files more complex is that the elements and element properties are less defined structure of a standard data storage structure, and more of a named object that relies on whatever software that read or writes it to give it meaning. This shows up in `.ply` files that contains more elements and properties like `multi_texture_vertex`, `multi_texture_face`, `tx`, `u`, `v`, `tn`, etc.

For this reason, our software will only really focus on the following elements and their accompanying properties that matches up nicely with the data structure used through out the program:
- vertex:  x, y, z, nx, ny, nz, s, t, red, green, blue, alpha,
- face: vertex_indices

Each elements groups are defined with a count, and each property are defied with a type with varying byte size. This is important for if the body is encoded as contiguous binary block, you are able to parse each element separately.
Each vertex's declaration is a collection of numbers corresponding to the fields defined in the header, filling in default values if fields are missing. Where as face declaration starts with a `count` tracking how many vertex makes up this face, and the numbers following it are the vertex indices.

We have chosen to parse by reading in a number of bytes at a time, depending on the field type, from the file and decode as ascii when it is necessary. This means the speed of parsing is slow but consistently grows at the total number of fields times the number of elements that makes use of those fields.
We know of a method from `numpy` that allows you to read from a bytes buffer as an array that runs at almost constant time when parsing vertex due to the consistent sizing per vertex declaration, but has a similar speed when parsing faces due to a varying number of vertex per face

The output is the same data structure as in `.obj` parsing
=== 2D shapes
==== `ngonGenerator` helper function
Generating circles comes up a few times in some of the 2D and 3D shapes generation methods, thus a helper function like `ngonGenerator` is very convenient.

The exact functionality and implementation varies depending on use cases, which is why the function is copied accross files instead of declared and imported. In general, it takes in:
- `n`: number of vertices generated
- `size`: the distance the vertices will be from (0, 0, z)
- `z`: the z coordinate of vertices

It follows:

Given step size in angle:

#align(center)[$theta = frac(2 pi, n)$]

for i in range(n) we create a new vertex at coordinate:

#align(center)[$(cos (i theta) times "size",sin (i theta) times "size", z)$]

==== Simple 2D shapes (triangle, rectangle, trapezoid, arrow)
These shapes are relatively simple, so each generator only takes as parameters a few basic arguments to scale them in different aspects. The vertices then gets their coordinate multiplied accordingly and populating `data["indices"]` is hardcoded.

==== n-gon shapes (pentagon, hexagon, circle, ellipse)
All of these shapes can be generated with some variation of the `ngonGenerator` function. Notably:
- Pentagon: n = 5
- Hexagon: n = 6
- Circle: n = 60
- Ellipse: n = 60, with a multiplier to the width of the n-gon in one of the axis

How these rings of vertices used to get triangulated is that they all have 1 common vertex, and then iterate around the n-gon for the other 2 vertices. This method is simple and ensures the correct ordering of the indices but can leads to rendering artifacts around the common vertex.

How they are currently triangulated is adding an extra vertex in the center of the `n-gon` and manually implementing the GL_TRIANGLE_FAN mode with GL_TRIANGLES.

=== 3D shapes
==== `quads2triangles` helper function
A lot of 3d shapes are more conveniently generated as quads (4 sided polygon). However, to be able to render in mode GL_TRIANGLES, we need to convert these lists of quads into a list of triangles.

It follows:
#align(center)[```python
  #      0.----.3
  #       |\   |
  #       | \  |
  #       |  \ |
  #       |   \|
  #      1'----'2
  # inputQuad = [0,1,2,3]
  res = []
  for quad in listOfQuads:
    res.append([[quad[0],quad[1],quad[2]]])
    res.append([[quad[0],quad[2],quad[3]]])
  return res
```]
Note that the method requires that quads part of the input list needs to have vertices indexed in a counter clockwise direction. Usage of this method would need some consideration in how the listOfQuads are generated.

==== `normalsGenerator` helper function
Normals generation follows the graph below.
#figure(
  image("images/shapeGen-normals.svg", width: 100%),
  caption: [Normals generator],
)
One notible consequence of this algorithm is that vertices that are part of a lot of faces will have its normal heavily biased towards whatever the largest group of faces that shares normal direction. This would encourage the model designers have its `vertices` be evenly spread and prefer to have `indices` mostly tile the surface than concentrate around 1 vertex

==== `uvSlicer` helper functions
A simple over view of the slicer algorithm is as follows
#figure(
  image("images/shapeGen-slicer-simple.svg", width: 100%),
  caption: [Slicer diagram (simple)],
)
The gist is that with the output `isTheSame` the model designer can thoughtfully plan slices on the model surface to beable to map the same vertex at multiple uv coordinates.

A more in-depth look into how the algorithm works is not important to the system as a whole, but a detailed diagram is provided as follows:
#figure(
  image("images/shapeGen-slicer-detailed.svg", width: 100%),
  caption: [Slicer diagram (detailed)],
)
==== Cube
The simplest 3d shape, establishes the generation pattern that is used futher down the line.
#align(center)[```python
  p = size/2
  obj["v"].append([ -p ,  p ,  p])
  obj["v"].append([ -p ,  p , -p])
  obj["v"].append([ -p , -p ,  p])
  obj["v"].append([ -p , -p , -p])
  obj["v"].append([  p , -p ,  p])
  obj["v"].append([  p , -p , -p])
  obj["v"].append([  p ,  p ,  p])
  obj["v"].append([  p ,  p , -p])

  listOfQuads = []
  # top
  listOfQuads.append([0,2,4,6])
  # bottom
  listOfQuads.append([7,5,3,1])

  for i in range(0,8,2):
    listOfQuads.append([(i+0)%8,(i+1)%8,(i+3)%8,(i+2)%8])
```]

We initialize `vertices` in pairs that creates 4 parallel edges of the cube going counter clockwise (in the code shown above it is parallel to the z axis).

Then quads of the top and bottom faces of the cube are hard coded, paying attention to "reverse" the order for the bottom face to ensure that it faces the correct way (backface culling).

Finally, as the order of vertex declaration is suitable, we can use a loop to iterate over the 4 side faces of the cube, with modulo operation `%` to be able to connect the last vertex pair to the first.

For `uvs`, the slicing is chosen to beable to flatten the shape into a cross shape which is a common unwrapping:

#columns(2, [
  #figure(
    image("images/cube-wrapped.PNG", width: 80%),
    caption: [Cube with texture],
  )
  #colbreak()
  #figure(
    image("images/cube-unwrapped.PNG", width: 80%),
    caption: [Cube unwrapped],
  )
  #colbreak()
])

==== Simple `ngonGenerator` and `quads2triangles` shapes (cylinder, cone, truncated cone, tetrahedron, prism)
All of these shapes are generated in a process similar to the Cube, as some combination of `ngonGenerator` for the top/bottom faces and a loop to generate quads as side walls:
- Cylinder: 2 n-gon top/bottom faces with a list of quads connecting the two
- Prism: 2 triangle top/bottom faces with a list of quads connecting the two
- Truncated cone: a Cylinder with 1 of the circles scaled down
- Cone: an n-gon pyramid, with an n-gon bottom face and a triangle fan as the side connecting to a vertex at the top
- tetrahedron: a specifically scaled cone with a triangle as a base

For `uvs`, we position a vertical slice, from pole to pole to form the left/right side of the uv map, as for the triangle fan on top and bottom, we place slices to split each triangle separately to beable to evenly split them along the top and bottom of the uv maps:
#pagebreak()

#figure(
  image("images/anim/anim-10.PNG", width: 100%),
  caption: [Cylinder textured],
)
#figure(
  columns(
    3,
    [
      #align(center, box(clip: true, width: 100%, height: auto, align(left, image(
        "images/anim/anim-09.PNG",
        width: 180%,
      ))))
      #align(center, box(clip: true, width: 100%, height: auto, align(left, image(
        "images/anim/anim-06.PNG",
        width: 180%,
      ))))
      #align(center, box(clip: true, width: 100%, height: auto, align(left, image(
        "images/anim/anim-03.PNG",
        width: 180%,
      ))))
      #colbreak()
      #align(center, box(clip: true, width: 100%, height: auto, align(left, image(
        "images/anim/anim-08.PNG",
        width: 180%,
      ))))
      #align(center, box(clip: true, width: 100%, height: auto, align(left, image(
        "images/anim/anim-05.PNG",
        width: 180%,
      ))))
      #align(center, box(clip: true, width: 100%, height: auto, align(left, image(
        "images/anim/anim-02.PNG",
        width: 180%,
      ))))
      #colbreak()
      #align(center, box(clip: true, width: 100%, height: auto, align(left, image(
        "images/anim/anim-07.PNG",
        width: 180%,
      ))))
      #align(center, box(clip: true, width: 100%, height: auto, align(left, image(
        "images/anim/anim-04.PNG",
        width: 180%,
      ))))
      #align(center, box(clip: true, width: 100%, height: auto, align(left, image(
        "images/anim/anim-01.PNG",
        width: 180%,
      ))))
    ],
    gutter: 0%,
  ),
  caption: [Cylinder stepping through being unwrapped],
)
#figure(
  image("images/anim/anim-00.PNG", width: 100%),
  caption: [Cylinder unwrapped],
)

==== Sphere
There are multiple ways to create a sphere, we chose uv sphere due to the similarity in construction with the earlier shapes.

In which, a sphere contains multiple `ngonGenerator` n-gons of various sizes and z offsets, akin to the latitudes of a globe. These rings are connected to adjacent loops akin to how the sides of a cylinder was generated, only for multiple levels.
At the pole, the nearest n-gon to the pole vertex is connected similar to how the cone was generated.

Uv-Sphere's `uvs` is generated the same as the cylinder above. This allows us to use a mercator projection map as a texture to create a globe:
#columns(2, [
  #figure(
    image("images/globe-wrapped.PNG", width: 80%),
    caption: [Globe],
  )
  #colbreak()
  #figure(
    image("images/globe-unwrapped.PNG", width: 80%),
    caption: [Globe unwrapped],
  )
])


==== Torus
To generate a Torus, we need to take into consideration its properties.
For it roundedness, we can define it as cutting the torus in half (bisecting) through the plane containing the z axis (the center of the torus's hole) and have its cross section be a circle. The cross section of the torus should be a circle regardless of where you break it in half. In essence we are revolving a circle around some center axis (eg. the z axis in a 3d x y z coordinate system).

Because we are working with computers, it makes more sense to only generate a few slices, a few angles of the torus bisection to create a circular cross section, to avoid having to generate and render an infinite amount of vertices. So each "circular cross section" would be an `n-gon` shape and around the torus, there should only be `m` cross sections where `m` is a positive integer.

It is difficult to generate an `n-gon` cross-sections at different angles of bisection. So, instead of generating `m` `n-gon` cross sections, we can generate 1 piece of each `m` cross sections `n` times. To motivate this approach, imagine cutting the doughnut along the xy plane. You will see that the cross section now will be composed of 2 circles centered on the center of the torus' hole, one for the outside edge of the doughnut, one for the inner edge. We can think of making `m` pieces with an ` ngonGenerator` generator producing `m-gon`s that are centered on the axis of revolution (the z axis). These `m-gon`s would have its radius and z offset borrowed from a point along the surface of the torus.

This means, in practice:
- we first generate a temporary `n-gon` offset from the z axis
- borrow the measurements of its vertices to generate our `m-gon`s making up the structure of our torus
- have some clever loops to connect these `m-gon`s' vertices together to form the surface of the torus

To generate the `uvs` we do a slice along an `n-gon` to define the left/right edges of the uv map, then do another slice along an `m-gon` to define the top/bottom of a uv map. The result is as follows:

#columns(2, [
  #figure(
    image("images/torus-wrapped.PNG", width: 80%),
    caption: [Torus with texture],
  )
  #colbreak()
  #figure(
    image("images/torus-unwrapped.PNG", width: 80%),
    caption: [Torus unwrapped],
  )
])
Notice how the surface of the torus perfectly maps every point to a 2D surface where the top/bottom edge of the uv is connected and the left/right of the uv is connected.

==== Surface
Surface rendering takes in a function z = f(x,y) where f(x,y) is a python lambda:
example: #align(center)[```python
func = lambda x, y: numpy.sin(x) + numpy.cos(y)
```]

It also takes in parameters to control the limits of the surface to be shown in the x and y direction (`+-limx` and `+-limy`).

We consider a small slice of the xyz coordinate space where we want to render the surface of our function.
It spans `+-limx` in the x direction, `+-limy` in the y direction and infinitely in the z direction.
We populate it evenly with a vertex every dx and dy, and have that vertex's z offset be determined by the lambda function provided.
Lastly, we can connect these vertices with their neighbors to create the surface of our function.
Note that this implementation can not handle illegal (eg. divide by 0) or limits and can't render (or render accurately) discontinuous functions.

Since the `limx` and `limy` defines a rectangle area and the surface is continuous (by limitations), `uvs` are very simple to map almost 1 to 1

== Textures
When we want to render objects, textures are often applied on top of meshes. This allows artists to separate the work of texturing from modelling.

In our application, we support the use of textures through materials. Thus, we can define a texture for each of $K_a$, $K_d$, $K_s$ and $N_s$, the parameters of a material.

The material is then applied to a subpart of the object. In order to communicate this information to the shader program, we use materials. These are updated for each part of the mesh separately. The details of the implementation can be observed in @texture_management.

#figure(
  image("images/texture_management_diagram.png", width: 100%),
  caption: [Texture management],
) <texture_management>

== Shaders
In a given scene, each object is associated with a shader program. A shader program is created from 2 shaders: a vertex shader and a fragment shader. Specifically, when a program is created (in `Pipeline.update_program`), the 2 shader files are uploaded to the GPU before being compiled. They are then linked into a program, and the 2 former shader objects are destroyed. \

However, the shaders might need some associated data: uniforms and textures. The `UManager class` is charged to handle these.
- #underline[uniforms]: \ #text[
    The uniforms are separated in 2 categories: static and dynamic.\
    As the name suggests, the static ones stay the same during the whole execution of the program, while the dynamic ones change from frame to frame.\
    There are currently only 2 dynamic uniforms: one to track the time passed from the start of the execution (`float iTime`), and another to track the mouse position (`vec4 iMouse`). Dynamic uniforms are computed for each frame and are declared in `tkwindows.py`, thus this type of uniforms is not available for the final user. However, static uniforms can be defined by the user and passed as parameters in `Pipeline.add_object` during the creation of each object.
  ]
- #underline[textures]: \ #text[
    Textures are uploaded once when they are imported through `Pipeline.add_object` or `Pipeline.update_object`. Their location is then stored by the program and bound to units when needed by a shader program. The information is communicated to the vertex and fragment shaders through uniforms: the `sampler2D *_map` ones.
  ]

== Lighting <lighting>

The lighting of a scene can completely change its final rendering, hence it plays a major role in computer graphics. In this project, we chose to handle scene lights thanks to a data structure that is passed to the fragment shader as a uniform. This uniform is in fact an array of lights, to enable the definition of multiple lights.
A light is declared in python as an instance of the class `Light`, that is simply a container to hold the attributes defining the light. \
Currently, the class is as follow:
#align(center)[#raw(read("../src/light.py"), lang: "python", block: true)]

With the light passed down to the fragment shader, we simply have to apply a formula (Goureaud, Phong, ...) to obtain the final color.\
The surface color is actually obtained through the fragment color (from the vertex shader via interpolation) and the material $K_d$ component. It is computed as the product of the 2: `frag_color * kd_factor * texture(kd_map, frag_tex_coord).rgb`.
Here, we can see why we separate the $K_d$ component in 2 parts: the `kd_factor` is defined when the material is a vector, and the `kd_map` is defined when a texture is used.

We also provide the support for materials by defining a set of default values for the different variables used during Phong, Phong-Blinn or Goureaud shading.

== GUI
// explain user interface choices and navigation
The graphical user interface (GUI) is composed of a GL display window left and an option panel right.
#figure(
  image("images/gui.png", width: 100%),
  caption: [Application interface],
)
The left panel displays the scene selected by the user on the left panel under the option "Displaying". In the top left corner a little window indicates the frame displayed per second as well as the frame rate lowest 1% computed on a 1s time window.
This panel supports mouse interaction through the use of camera: the user can change the direction of the camera by dragging the mouse with left click, zoom with mouse wheel and change the camera position in the scene by dragging the mouse with right click.

The right panel provides the ability for the user to change the scene itself. They can select a predefined scene or import an `.obj` file under the "Scene" section. The "Lighting" option apply a given shading program to every object in the scene (some scenes may have objects with different programs). Other options allow the user to change the number of lights, enable wireframe mode or change the rotation speed of the scene.

The GUI window is implemented thanks to the python module Tkinter.

== Keyboard bindings <keybindings>
Tkinter allows users to bind functions to different key presses via the following format
```python
tkElement.bind("<key/mouse_action>", command = function())
```
Using this we implement a few bindings:
- `"<Mouse>"`: `trackball` camera orbit, zoom, and pan
- `"<KeyPress-Control_L>"`/`"<KeyRelease-Control_L>"`: Modifier key to speed up camera zoom and pan speed
- `"<Key-Control_L>"`/`"<KeyRelease-Control_L>"`: Modifier key to speed up camera zoom and pan speed
- `"<Key-f>"`/`"<Key-g>"`/`"<Key-p>"`/`"<Key-b>"`/`"<Key-i>"`/`"<Key-u>"`: Switching between shading modes, similar to CGLibs' bindings
- `"<Key-t>"`: Toggle Texture rendering
- `"<Key-w>"`: Toggle Wireframe mode
- `"<Key-c>"`: Toggle Backface culling
- `"<Key-s>"`: Save an image to the specified directory
- `"<Key-l>"`: Export image and labeling to the COCO dataset
- `"<Key-h>"`: Toggle the help menu
- `"<F11>"`: Toggle Sidebar
- `"<Escape>"`: Exit out of entry text box or close the program

== Synthetic Image Generation - Ground Truth Labels
In computer vision field, numerous taks demand image datasets. These datasets can be used for training Machine Learning models, or to test various algorithms. Historically, these datasets have been created from real world pictures, captured through a physical device. This introduces noise and inacurracy, through the very process of capturing images (for example an imperfect lens). Furthermore, the images have to be processed by a human in order to add some data, like labels or shape masks. As the datasets grows in size, this represents a long and repetitive task.

Nowadays, a lot of datasets are created and labelled automatically thanks to rendering engines, allowing the generation of massive data and precise annotations. In this project, we implement a way of generating such datasets, and provide automatic annotations.

For a single view, we can render the scene in different formats, for a diversity of applications.

=== Depth Estimation
This rendering mode displays on each pixel the distance from the near plane of the camera to the object. This distance is linearized from the depth buffer between the near and far plane, so a full black pixel correspond to an object next to the camera and a full white pixel correspond to an object located at the far plane. \
In practice, an object cannot be sticked to the camera because of the near plane so the only fully black pixels correspond to an absence of object (no fragment produced).

*Implementation*\
To render such a picture, the scene is rendered normally until the fragment shader. The vertex shader produces the fragment position on the screen, with the depth information. However this depth is not linear because of the perspective transformation.
This means that the information will be degraded as the objects get closer to the far plane. We chose to linearize the depth by applying these formula to the depth in output of the vertex shader:
#align(center)[$
  z_("ndc") = "fragment_depth" times 2 - 1 \
  z = (-2 "far" "near") / (z_"ndc" ("far" - "near") - ("far" + "near"));
$]

Hence $z$ is the distance between the camera and the object in the fragment considered (pixel). To display this information through the grayscale, we divide $z$ by the far plane distance (`far`) to normalize it between 0 and 1.

Results can be seen in @depth_results.

#underline[Note]: Due to the fact that we operate an inversion in regard to $z_"ndc"$, some information is lost due to the precision of the initial depth given by the vertex shader.

=== Instance Segmentation
This rendering mode displays each object as a flat, solid colored mask. Each object instance has its own color and the depth ordering of the objects is respected.

*Implementation*\
For this rendering mode, we apply the same method as for the depth rendering: only the fragment shader changes compared to a normal rendering.
When this mode is used, each object is attributed a different color that is passed to the shading program via the `vec3 iColor` uniform. Then, the fragment shader simply return this color. This allow each object to be rendered as a colored mask, while keeping the correct depth ordering of the scene.

Results can be seen in @masks_results.

=== Object Detection with Labelled Bounding Boxes
This rendering mode displays the scene with each object associated delimited by a bounding boxed labelled with its name. The bounding boxes are dynamically computed as the scene is rendered.

The bounding boxe caracteristics can then be exported to COCO format (see @coco).

*Implementation*\
In this rendering mode, each frame is rendered in 2 passes:
- a first for the normal render
- a second to compute the overlay (the bouding boxes and their labels)

During this second pass, each object is treated separately from the others. One object is rendered offscreen on the GPU, with the mask rendering mode. This way, the fragment shader part is very cheap to compute, and produces enough information to infer the object bounding box. The array produced by the offscreen rendering is then transferred to the CPU that determines the object bounding box.

We accumulate like this the bounding boxes caracteristics of every object in the scene, before creating the overlay on the CPU (a transparent frame with the bounding boxes and labels drawn) and applying it on the current frame, drawn in the first pass.

However, this approach causes at least twice as much computations (without counting the context switches and offscreen buffer clears) so this rendering mode produces much higher frame computation times.

Results can be seen in @bbox_results.

=== Common Objects in Context (COCO) dataset format <coco>
==== COCO file
COCO is a dataset involving a annotation file and a large set of images that the file describes.
It is a `.json` file given by the following format:

#figure(
  ```json
  {
    "info": {},         // Optional
    "licenses": [],     // Optional
    "images": [],
    "annotations": [],
    "categories": []
  }
  ```,
  caption: [Annotation file adapted from https://docs.aws.amazon.com/rekognition/latest/customlabels-dg/md-coco-overview.html],
)
For the sake of simplicity in this project, we will only be filling out the neccessary fields `"images"`,`"annotations"`,`"categories"`.

Before you can export labels and images, the user needs to load coco.json file with a specified file path. By default, this file is located at `./outputs/coco.json`

==== Images
Upon a press of a button, the `viewport` will capture the current frame displayed and a list of bounding boxes generated from the `labeling` system.
This data is then used to build up an image information list
```python
coco_image = {
  "id"            : image_id,
  "width"         : self.viewport.window_size[0],
  "height"        : self.viewport.window_size[1],
  "file_name"     : Path(image_path).name,
  "date_captured" : datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
}
```
Where `"id"` is generated from taking the total number of images in the dataset,
`"file_name"` will be the image's id, and the rest of the fields are self explainatory.
We recognize the possibilty of having duplicates in hopes that the dateset will only ever be added to.

Then, this image data is appended to the dictionary copy, along with the image file itself being saved to a folder in the same directory as the coco file with the same name.

==== Categories
We are assuming that "categories" are reused when describing objects of the same kind in images (so if a scene contains multiple copy of the same object, they will use the same category in their annotations).
Each category object follows this format.
```python
cat = {
    "id"   : cat_id,  # Category id is also generated based on the existing categories count
    "name" : c        # Name is captured directly from the labeling system
}
```
From each bounding box and object name pairs given by the `labeling` system, we check if the coco dataset already contain a category with that name, and add a new one of not, then a translation dictionary between the category name and id `cat_dict` is created to be used in the annotation phase.

==== Annotations
With the given bounding box and object name pairs, the image id, the category name-id dictionary from previous sections, we can construct annotation objects:
```python
for a in bounding_boxes:
  self.coco_dict["annotations"].append({
    "category_id" : cat_dict[a[0]], # a[0] contains the object name
    "image_id"    : image_id,
    "bbox"        : a[1],           # a[1] has the bounding box information
  })
```
Finally, the dictionary copy, now with new labels and data, gets JSON encoded and written to the `coco.json` file

// = Performance

// Performance and frame rate has not been yet investigated.

= Results
#let im(path) = { image("images/" + path, width: 100%) }
== Basic Shapes
#figure(
  grid(
    columns: 2,
    column-gutter: 1em,
    im("basic_shapes/triangle.png"), im("basic_shapes/rectangle.png"),
    im("basic_shapes/pentagon.png"), im("basic_shapes/hexagon.png"),
    im("basic_shapes/circle.png"), im("basic_shapes/ellipse.png"),
    im("basic_shapes/trapezoid.png"), im("basic_shapes/star.png"),
    im("basic_shapes/arrow.png"),
  ),
  caption: [2D shapes],
)
#figure(
  grid(
    columns: 2,
    column-gutter: 1em,
    im("basic_shapes/cube.png"), im("basic_shapes/sphere.png"),
    im("basic_shapes/cylinder.png"), im("basic_shapes/cone.png"),
    im("basic_shapes/truncated_cone.png"), im("basic_shapes/tetrahedron.png"),
    im("basic_shapes/torus.png"), im("basic_shapes/prism.png"),
  ),
  caption: [3D shapes (coloration with normals)],
)

#grid(
  columns: 2,
  column-gutter: 1em,
  figure(im("basic_shapes/surface.png"), caption: [mathematical surface:\ $z=sin(x)+sin(y)$]),
  figure(im("basic_shapes/surface2.png"), caption: [mathematical surface:\ $z=cos(sqrt(x^2+y^2))$]),
)

== Atoms
#figure(
  grid(
    columns: 2,
    im("atoms/hydrogen.png"), im("atoms/helium.png"),
    im("atoms/lithium.png"), im("atoms/carbon.png"),
    im("atoms/oxygen.png"), im("atoms/aluminium.png"),
  ),
  caption: [Atoms],
)

== Molecules
#figure(
  grid(
    columns: 2,
    im("molecules/co2.png"), im("molecules/h2o.png"),
  ),
  caption: [Molecules],
)

== Materials
The @materials displays the variety of materials made available to the user by default. The top row is rendered with the Phong shader, and the bottom row is rendered with Goureaud shader. Each column is a different material used on the same sphere mesh.
#figure(
  align(center, box(clip: true, width: 100%, height: auto, align(left, image(
    "images/materials.png",
    width: 180%,
  )))),
  caption: [Default materials],
) <materials>

== Custom scenes
Using our scene builder, we can combine several objects imported from different `.obj` files to create a more complex scene. Here, the tea pot, the table and chairs and the plane come from 3 different files. The objects are arranged (scaled, translated and rotated) with their respective model matrix.
#figure(
  grid(
    columns: 2,
    column-gutter: 1em,
    crop("images/tea_and_table.png"), crop("images/tea_and_table_wireframe.png"),
  ),
  caption: [Complex scene (tea and table)],
)

== Synthetic image generation
#grid(
  columns: 2,
  gutter: 1em,
  figure(
    image("images/castle_rgb.png", width: 100%),
    caption: [original image],
  ),
  [#figure(
    image("images/castle_mask.png", width: 100%),
    caption: [Masks],
  ) <masks_results>],

  [#figure(
    image("images/castle_depth.png", width: 100%),
    caption: [Depth],
  ) <depth_results>],
  [#figure(
    image("images/castle_labels.png", width: 100%),
    caption: [Bounding boxes],
  ) <bbox_results>],
)

The following is a more elaborate example scene for training recognition of human roles on the war battle ground to have weapons powered by AI avoid harming non combatant medical staffs:
#figure(
  image("images/!!war.png", width: 100%),
  caption: [Battle field scene],
)

= Challenges encountered
== Camera
The integration of cameras inside the project architecture raised some questions about the project modularity and organisation. Indeed, cameras are needed to represent a 3D scene and one could decide to not provide any support from the library and ask the user to compute the view and projection matrices directly inside the vertex shader.
This raises concerns about inputs, that then have to pass through uniforms, and about debugging. Indeed, debugging a Python code is much more convenient than debugging one written in GLSL, especially when it comes to matrix computations and hardware compatibility issues.

This reasons led us to create the `Camera` class, a pattern providing 3 main functions: `view_matrix`, `_projection_matrix` and `update`. The first 2 return the corresponding matrices and the latter returns an array of uniforms updated with the "projection" and "view" fields.

Then, once a camera implementation is passed to the main program, the user simply has to collect the "view" and "projection" uniforms in the vertex shader to compute the final vertices position.
== Tools
As the shape generators were being written, a lot of operations felt like they could be extracted out/become generalized as shared function. This brought in new challenges when thinking about how one would generate normals or generate the uv splicing given any shapes as input, as you can't just hard code the "optimal" solution per shape anymore.

The `normalsGenerator`, given how it works, has some rendering artifacts depending on specific vertex's configuration, and is also the slowest part of any shape generation steps, which is unideal.

The `uvSlicer` went through countless iteration and bugsfixes and changes to its operation as it was being developped and as needs rising while applying it in uv-mapping the shapes. Original versions of the slicer had failed attempts at optimization of the side assignment and vertex copying to limit the ammount of nested looping that the current working version has. And the amount of effort went into building this tool doesn't justify its usage as a "time saving" shortcut to uv mapping.

= AI Usage
We hereby certify that no AI has been used in the redaction of this report.

Claude free version has been used to correct certain parts of the code.
In no case AI has been use to design the structure of our project nor took major part in the writing of the code files. It has been used as a debugging/theoretical help tool rather than a coding support.

= Sources
The source code for this project can be found in this public Github repository #link("https://github.com/LeCongMinhKhang/graphics_programming").

#pagebreak()
#outline(title: "List of Figures", target: figure.where(kind: image))

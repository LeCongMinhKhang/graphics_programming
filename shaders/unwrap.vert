#version 330 core

layout(location = 0) in vec3 position; // vertex position (object space)
layout(location = 1) in vec3 color; // vertex color
layout(location = 2) in vec2 uv; // uv coordinates
layout(location = 3) in vec3 normal;

uniform mat4 projection, view, model; // space transformation matrices
uniform float iRotation; // rotation period, if 0 then no movement
uniform float iTime; // seconds

out vec3 frag_color; // vertex color
out vec3 frag_normal; // world space
out vec2 frag_tex_coord; // texture coordinates

#define PI 3.14159265358979323846

void main() {
    // unwrap
    vec3 pos;
    if (iRotation == 0) {
        pos = position;
    } else {
        pos = position * ((iRotation - 0.5) / 9.5) + 2 * (vec3(uv, 0.0) + vec3(-0.5, -0.5, 0.0)) * ((10 - iRotation) / 9.5);
    }

    frag_normal = mat3(transpose(inverse(model))) * normal;
    frag_color = color; // for interpolation
    frag_tex_coord = uv;

    gl_Position = projection * view * model * vec4(pos, 1.0);
}

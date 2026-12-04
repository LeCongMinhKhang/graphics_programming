#version 330 core

layout(location = 0) in vec3 position; // vertex position (object space)
layout(location = 1) in vec3 color;
layout(location = 2) in vec2 uv; // uv coordinates
layout(location = 3) in vec3 normal;

uniform mat4 projection, view, model; // space transformation matrices
uniform float iRotation; // rotation period, if 0 then no movement
uniform float iTime; // seconds

flat out vec3 frag_color; // vertex color
flat out vec3 frag_normal; // world space
flat out vec2 frag_tex_coord; // texture coordinates

#define PI 3.14159265358979323846

void main() {
    // rotation
    mat4 rot;
    if (iRotation > 1e-6) {
        float theta = 2. * PI * iTime / iRotation;
        rot = mat4(
                cos(theta), sin(theta), 0., 0.,
                -sin(theta), cos(theta), 0., 0.,
                0., 0., 1., 0.,
                0., 0., 0., 1.
            );
    } else {
        rot = mat4(1.);
    }

    frag_normal = mat3(transpose(inverse(rot * model))) * normal;
    frag_color = color; // for interpolation
    frag_tex_coord = uv;

    gl_Position = projection * view * rot * model * vec4(position, 1.0);
}

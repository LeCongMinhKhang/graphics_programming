#version 330 core

struct Light {
    vec3 position; // world space
    vec3 color;
    float intensity;
};

layout(location = 0) in vec3 position;
layout(location = 1) in vec3 color;
layout(location = 2) in vec2 uv;
layout(location = 3) in vec3 normal;

uniform mat4 projection, view, model;
uniform float iRotation; // rotation period, if 0 then no movement
uniform float iTime; // seconds
uniform vec3 view_pos; // camera position in world space

out vec3 frag_pos; // world space
out vec3 frag_color;
out vec2 frag_tex_coord;
out vec3 frag_normal; // world space

#define PI 3.14159265358979323846
#define MAX_LIGHTS 16

// lights
uniform Light lights[MAX_LIGHTS];
uniform int num_lights;

// coloring mode
uniform bool iNormalDebug;

// material
uniform sampler2D ka_map;
uniform sampler2D kd_map;
uniform sampler2D ks_map;
uniform sampler2D ns_map;
uniform vec3 ka_factor;
uniform vec3 kd_factor;
uniform vec3 ks_factor;
uniform float ns_factor;

vec3 calcLight(vec3 kd, vec3 ks, Light light, vec3 N, vec3 V, float shininess) {
    vec3 L = normalize(light.position - frag_pos); // toward the light
    vec3 radiance = light.color * light.intensity;

    // diffuse
    float diff = max(dot(N, L), 0.0);

    // specular (Phong: reflect the incoming light direction about N)
    float spec = 0.0;
    if (diff > 0.0) { // only if the face sees the light
        vec3 R = reflect(-L, N);
        spec = pow(max(dot(R, V), 0.0), shininess);
    }

    // diffuse is tinted by Kd, specular by Ks
    return radiance * (diff * kd + spec * ks);
}

void main() {
    // rotation about Z (GLSL is column-major: each group of 4 is a column)
    mat4 rot = mat4(1.0);
    if (iRotation > 1e-6) {
        float theta = 2.0 * PI * iTime / iRotation;
        float c = cos(theta), s = sin(theta);
        rot = mat4(
                c, s, 0., 0.,
                -s, c, 0., 0.,
                0., 0., 1., 0.,
                0., 0., 0., 1.
            );
    }

    // space transformations
    mat4 world = rot * model;
    vec4 world_pos = world * vec4(position, 1.0);
    vec4 view_space_pos = view * world_pos;

    frag_pos = world_pos.xyz;
    frag_tex_coord = uv;
    frag_normal = transpose(inverse(mat3(world))) * normal;

    // color
    if (iNormalDebug) {
        frag_color = normalize(frag_normal) * 0.5 + 0.5;
    } else {
        // Gouraud shading (lighting computed per vertex)
        vec3 ka = ka_factor * texture(ka_map, frag_tex_coord).rgb;
        vec3 kd = kd_factor * texture(kd_map, frag_tex_coord).rgb;
        vec3 ks = ks_factor * texture(ks_map, frag_tex_coord).rgb;
        float ns = ns_factor * texture(ns_map, frag_tex_coord).r;

        vec3 N = normalize(frag_normal);
        vec3 V = normalize(view_pos - frag_pos);

        frag_color = ka * color;
        for (int i = 0; i < num_lights; ++i) {
            frag_color += calcLight(color * kd, ks, lights[i], N, V, ns);
        }
    }

    gl_Position = projection * view_space_pos;
}

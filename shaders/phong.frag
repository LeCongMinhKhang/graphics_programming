#version 330 core

#define MAX_LIGHTS 16

struct Light {
    vec3 position; // world space
    vec3 color;
    float intensity;
};

in vec3 frag_pos; // world space
in vec2 frag_tex_coord;
in vec3 frag_normal; // world space
in vec3 frag_color;

out vec4 out_color;

uniform vec3 view_pos; // camera position in world space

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

// lights
uniform Light lights[MAX_LIGHTS];
uniform int num_lights;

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
    if (iNormalDebug) {
        out_color = vec4(normalize(frag_normal) * 0.5 + 0.5, 1.0);
    } else {
        vec3 ka = ka_factor * texture(ka_map, frag_tex_coord).rgb;
        vec3 kd = kd_factor * texture(kd_map, frag_tex_coord).rgb;
        vec3 ks = ks_factor * texture(ks_map, frag_tex_coord).rgb;
        float ns = ns_factor * texture(ns_map, frag_tex_coord).r;

        vec3 N = normalize(frag_normal);
        vec3 V = normalize(view_pos - frag_pos);

        vec3 result = ka * frag_color;
        for (int i = 0; i < num_lights; ++i) {
            result += calcLight(frag_color * kd, ks, lights[i], N, V, ns);
        }

        out_color = vec4(result, 1.0);
    }
}

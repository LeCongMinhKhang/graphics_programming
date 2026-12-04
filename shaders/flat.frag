#version 330 core

flat in vec2 frag_tex_coord;
flat in vec3 frag_normal; // world space
flat in vec3 frag_color;

out vec4 out_color;

// coloring mode
uniform bool iNormalDebug;

// materials
uniform sampler2D kd_map;
uniform vec3 kd_factor;

void main() {
    if (iNormalDebug) {
        out_color = vec4(normalize(frag_normal) * 0.5 + 0.5, 1.0);
    } else {
        out_color = vec4(frag_color * kd_factor * texture(kd_map, frag_tex_coord).rgb, 1.0);
    }
}

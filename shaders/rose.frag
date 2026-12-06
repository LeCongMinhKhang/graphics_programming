#version 330 core

in vec3 frag_pos; // world space
in vec3 frag_normal; // world space

uniform vec2 iResolution;
uniform float iTime; // in seconds
uniform vec2 iMouse;
out vec4 fragColor;

// UTILS ==============================

#define PI 3.14159265358979323846
#define PHI 1.61803398874989484820459
#define FLT_MAX 1e35
#define DIST_CONTACT 0.01
#define MAX_STEPS 100
#define MAX_DIST 60.
#define BOUND_R 3.5 // prevent distance searching outside of sphere of this radius
// #define DISPLAY_NORMAL_COLOR

#define rot(a) mat2( cos(a), -sin(a), sin(a), cos(a) )

struct Camera {
    vec3 pos;
    vec3 look_at;
    float viewport_width;
    float viewport_height;
    float dist_viewport;
};

// LOGICAL OPERATORS ==============================

float opI(float d1, float d2) {
    return max(d1, d2);
}

float opU(float d1, float d2) {
    return min(d1, d2);
}

float opS(float d1, float d2) {
    return max(-d1, d2);
}

// SPATIAL OPERATORS ==============================

vec3 scale_op(vec3 p, vec3 s) {
    return p * s;
}

vec3 rotZ_op(vec3 p, float angle) {
    p.xy *= rot(angle);
    return p;
}

vec3 rotY_op(vec3 p, float angle) {
    p.xz *= rot(angle);
    return p;
}

vec3 rotX_op(vec3 p, float angle) {
    p.yz *= rot(angle);
    return p;
}

// viewed in an Inigo Quilez short
vec3 organic(vec3 p, float amplitude) {
    return p + amplitude * sin(p.yzx);
}

// NOISE FUNCTIONS ==============================

float N21(vec2 p) {
    vec3 a = fract(vec3(p.xyx) * vec3(213.897, 653.453, 253.098));
    a += dot(a, a.yzx + 79.76);
    return fract((a.x + a.y) * a.z);
}

vec2 N22(vec2 p) {
    float n = N21(p);
    return vec2(n, N21(n + p));
}

float gold_noise(in vec3 v, in float seed) {
    v += 13.;
    return fract(tan(distance(v * PHI, v) * seed) * v.x);
}

float voronoi3D(vec3 uv) {
    float resolution = 1.;
    float dmin = 2. * resolution * resolution; // distance to closest voronoi cell
    vec3 ruv = mod(uv, resolution); // relative uv in the cell
    vec3 id;
    vec3 rvoi;
    vec3 d;
    for (int i = -1; i < 2; i++)
        for (int j = -1; j < 2; j++)
            for (int k = -1; k < 2; k++) {
                id = (uv - ruv) / resolution; // id of cell
                id += vec3(i, j, k);
                rvoi = (vec3(i, j, k) + vec3(
                            gold_noise(id, 33.),
                            gold_noise(id + resolution * .3, 33.),
                            gold_noise(id + 23., 33.)
                        )) * resolution; // relative pos of voroi point
                d = ruv - rvoi;
                dmin = min(dmin, dot(d, d));
            }
    return sqrt(dmin) / resolution;
}

float rand(float x) {
    return fract(sin(x * 9334. + 33.) * 10.0);
}

// CODE ===============================

// source: https://www.shadertoy.com/view/XsdyWr
float sdPetal(vec3 p, float s) {
    p = p * vec3(0.8, 1.5, 0.8) + vec3(0.1, 0.0, 0.0);
    vec2 q = vec2(length(p.xz), p.y);

    float lower = length(q) - 1.0;
    lower = opS(length(q) - 0.97, lower);
    lower = opI(lower, q.y);

    float upper = length(q - vec2(s, 0)) + 1.0 - s;
    upper = opS(upper, length(q - vec2(s, 0)) + 0.97 - s);
    upper = opI(upper, -q.y);
    upper = opI(upper, q.x - 2.0);

    float region = length(p - vec3(1.0, 0.0, 0.0)) - 1.0;

    // divide by the largest axis scale (1.5) so the distance never overestimates
    return opI(opU(upper, lower), region) / 1.5;
}

const int layer_nb = 8;
const int LAYERS[layer_nb] = int[](3, 3, 4, 5, 5, 5, 5, 5); // global const, not rebuilt per call

float sdFlower(vec3 p) {
    p = organic(p, .1);
    float min_dist = FLT_MAX;

    for (int layer = 0; layer < layer_nb; layer++) {
        float progress = float(layer) / float(layer_nb);
        // float sc = (2. - progress) / 2.;
        // float sc = (1. - sqrt(float(layer + 1) / float(layer_nb))) + .2;
        float sc = ((1. - sqrt(progress)) + .1) * 3.;
        // float sc = ((1. - progress) + .1) * 3.;
        float curvature = 3. * (1. - progress) + 1.5;
        vec3 pl = (p + vec3(0., progress * progress * 2., 0.)) * sc;
        int petal_nb = LAYERS[layer];
        vec3 petal_height = vec3(1., (3. - progress * 2.), 1.);

        for (int i = 0; i < petal_nb; i++) {
            vec3 pp = rotY_op(
                    pl / petal_height,
                    float(i) / float(petal_nb) * 2. * PI + rand(float(layer))
                ) + vec3(.2, .05, .1) * (2. * rand(float(i)) - 1.) * progress;
            float f = sdPetal(pp, curvature);
            min_dist = min(min_dist, f / sc); // undo the layer scaling
        }
    }
    return min_dist;
}

float firefly(vec2 p_pos, vec2 p_center, float p_radius) {
    // return vec3(exp(-2.));
    vec2 d = (p_pos - p_center) / p_radius;
    return exp(-dot(d, d));
}

vec3 fireflies(vec2 uv) {
    vec3 firefly_col = vec3(194, 252, 6) / 256. * 1.7;
    float time = iTime / 3. + 3.;

    vec3 col = vec3(0.);
    for (int i = 0; i < 50; i++) {
        vec2 rnd = N22(vec2(i, i * 2));
        col += firefly(
                uv * 2.,
                vec2(cos(time * rnd.x + float(i)) * 2.0, sin(time * rnd.y + float(i))),
                .05 * cos(time * 20. * rnd.x + float(i)) * max(rnd.y, .01)
            );
    }
    col *= firefly_col;
    return col;
}

vec4 grain(vec4 c, vec2 uv) {
    return vec4(mix(.9, 1.2, N21(uv)) * c.xyz, c.w);
}

float get_dist(vec3 p) {
    float db = length(p) - BOUND_R;
    if (db > 1.0) return db; // conservative lower bound on the real distance
    return sdFlower(p);
}

// ENGINE ==============================

vec3 get_normal(vec3 p) {
    vec2 e = vec2(0.01, 0.0);
    return normalize(vec3(
            get_dist(p + e.xyy) - get_dist(p - e.xyy),
            get_dist(p + e.yxy) - get_dist(p - e.yxy),
            get_dist(p + e.yyx) - get_dist(p - e.yyx)));
}

float ray_marching(vec3 ro, vec3 rd) {
    float dO = 0.; // dist of item hit
    for (int i = 0; i < MAX_STEPS; i++) {
        vec3 p = ro + rd * dO;
        float dS = get_dist(p);
        dO += dS;
        if (dS < DIST_CONTACT) break;
        if (dO > MAX_DIST) {
            break;
        }
    }
    return dO;
}

vec3 calc_light(vec3 p, vec3 light_pos, vec3 light_color, vec3 n, vec3 v) {
    vec3 dv = light_pos - p;
    if (length(dv) < 1.) return vec3(1.);

    vec3 l = normalize(dv); // light vector

    // ambient
    vec3 ambient_col = vec3(1.);
    float k_ambient = .3;

    // diffuse
    float dif = clamp(dot(n, l), 0., 1.); // dot product can be negative

    // cast shadows
    float d = ray_marching(p + n * DIST_CONTACT * 2., l);
    if (d < length(dv)) dif = 0.; // cast shadow

    return light_color * dif + k_ambient * ambient_col;
}

vec3 get_light(vec3 p) {
    // lights
    vec3 lo = vec3(0, 5, 5); // light origin
    lo.xz += 2. * vec2(cos(iTime), sin(iTime));

    vec3 n = get_normal(p); // surface normal at point p

    return calc_light(p, lo, vec3(1.), n, -normalize(p));
}

vec3 background(vec3 rd) {
    // sky
    // return vec3(53, 81, 92) / 100. - normalize(ray).y / 4.;

    vec3 dark_green = vec3(2, 48, 32) / 255. * 1.3;

    vec3 d = normalize(rd);
    float v = voronoi3D(d * 2.);

    return dark_green * v;
}

vec3 render(vec3 rd, vec3 ro) {
    // returns the color of pixel rendered
    // by ray of direction rd from origin ro

    float dS = ray_marching(ro, rd); // dist to a surface, id of item hit
    if (dS > MAX_DIST) // out of rendered distance, sky
        return background(rd);

    // an object has been hit
    vec3 p = ro + rd * dS; // hit point
    vec4 col_info = vec4(1, 0, 0, 0);
    vec3 col = col_info.xyz;
    vec3 light = get_light(p);

    #if defined(DISPLAY_NORMAL_COLOR)
    return get_normal(p); // for surface debugging
    #else
    return col * light;
    #endif
}

vec3 get_camera(vec2 uv, Camera camera) {
    vec3 forward = normalize(camera.look_at);
    vec3 right = normalize(cross(forward, vec3(0., 1., 0.)));
    vec3 up = cross(right, forward);

    return normalize(
        forward * camera.dist_viewport
            + uv.x * right * camera.viewport_width
            + uv.y * up * camera.viewport_height
    );
}

void main(void)
{
    vec2 uv = frag_pos.xy / 3.;
    // vec2 uv = 1. / 3. * frag_pos.xy / iResolution.xy - 0.5;

    vec2 m = -iMouse.xy / iResolution.xy + 0.5;

    // trackball
    const float radius = 30.;
    float yaw = m.x * 2. * PI;
    float pitch = clamp(m.y * PI, -1.5, 1.5); // stay away from the poles

    vec3 pos_camera = radius * vec3(
                sin(yaw) * cos(pitch),
                sin(pitch),
                cos(yaw) * cos(pitch)
            );
    vec3 look_at = normalize(-pos_camera); // look toward the origin

    Camera camera = Camera(
            pos_camera,
            look_at,
            2.,
            2. * iResolution.y / iResolution.x,
            4.
        );

    vec3 rd = get_camera(uv, camera);

    // flower
    vec4 flower = vec4(render(rd, pos_camera), 1.);

    // fireflies
    vec2 scaling = vec2(min(1., iResolution.x / iResolution.y), min(1., iResolution.y / iResolution.x));
    vec4 fireflies_col = vec4(fireflies(uv * scaling), 0.);
    fragColor = grain(max(flower, fireflies_col), uv);
}

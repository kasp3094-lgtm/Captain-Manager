// Light baker for the ship: works out how light from the lamps, screens and windows of a set of
// rooms bounces around in it, and writes it down for the game to look up.
//
// For every point (texel) of the surfaces it stores how bright and which colour the light is,
// once per light group (day lamps, night lamps…), and which way most of it comes from, so bumps
// and scratches still catch the light. It also bakes light probes in the air (to light people
// and moving things) and reflection probes (what shiny surfaces mirror).
//
// Method: direct light by sampling the lamps, then progressive radiosity: each pass gathers the
// light found by the pass before from the surfaces around a point, traced with Embree.
//
// Usage: baker scene.bin out.bin [bounces=4] [gather=192] [direct=1.0]
// The file formats are written and read by art/kit/bake.py.
#include <embree4/rtcore.h>

#include <algorithm>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <functional>
#include <thread>
#include <vector>

static const float PI = 3.14159265358979f;

struct V3 {
  float x = 0, y = 0, z = 0;
};
static inline V3 operator+(V3 a, V3 b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
static inline V3 operator-(V3 a, V3 b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
static inline V3 operator*(V3 a, float s) { return {a.x * s, a.y * s, a.z * s}; }
static inline V3 operator*(V3 a, V3 b) { return {a.x * b.x, a.y * b.y, a.z * b.z}; }
static inline V3 &operator+=(V3 &a, V3 b) { a.x += b.x; a.y += b.y; a.z += b.z; return a; }
static inline float dot(V3 a, V3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline V3 cross(V3 a, V3 b) {
  return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x};
}
static inline float len(V3 a) { return std::sqrt(dot(a, a)); }
static inline V3 norm(V3 a) {
  float l = len(a);
  return l > 1e-12f ? a * (1 / l) : V3{0, 0, 1};
}
static inline float lum(V3 c) { return 0.2126f * c.x + 0.7152f * c.y + 0.0722f * c.z; }

enum Flags : uint32_t {
  TWO_SIDED = 1,   // light bounces off both sides
  NO_LIGHTMAP = 2, // not part of the lightmap (glows, glass)
  GLASS = 4,       // rays pass through, tinted by its albedo
  LAMP = 8,        // its glow is already sampled as an area light: don't count it when hit
  NO_SHADOW = 16,  // rays ignore it
  PER_VERTEX = 32, // lit at its corners: each corner has a texel of its own
  NO_RASTER = 64,  // blocks light but has no texels of its own (backs of panels)
};

struct Vert { V3 p, n; float u, v, h; }; // h: which of two overlapping surfaces wins (the higher)
struct Point { V3 p, n; uint32_t texel; };
struct Tri { uint32_t a, b, c; };
struct Area { V3 c, u, v, rgb; uint32_t group, twoSided; };
struct Spot { V3 p, d, rgb; float cosIn, cosOut, radius; uint32_t group; };
struct Disc { V3 dir; float cosRad; V3 rgb; uint32_t group; };

static std::vector<Vert> verts;
static std::vector<Point> points;
static std::vector<Tri> tris;
static std::vector<V3> triAlb, triEmi;
static std::vector<uint32_t> triFlag;
static std::vector<Area> areas;
static std::vector<Spot> spots;
static std::vector<Disc> discs;
static std::vector<V3> envBase;
static uint32_t W, H, G, reflRes;
static RTCScene scene;

// ---- Random and low-discrepancy numbers ----------------------------------------------------

static inline uint32_t hashU(uint32_t x) {
  x ^= x >> 16; x *= 0x7feb352dU; x ^= x >> 15; x *= 0x846ca68bU; x ^= x >> 16;
  return x;
}
static inline float hashF(uint32_t x) { return hashU(x) * (1.0f / 4294967296.0f); }
static inline float radical2(uint32_t b) {
  b = (b << 16) | (b >> 16);
  b = ((b & 0x55555555u) << 1) | ((b & 0xAAAAAAAAu) >> 1);
  b = ((b & 0x33333333u) << 2) | ((b & 0xCCCCCCCCu) >> 2);
  b = ((b & 0x0F0F0F0Fu) << 4) | ((b & 0xF0F0F0F0u) >> 4);
  b = ((b & 0x00FF00FFu) << 8) | ((b & 0xFF00FF00u) >> 8);
  return b * 2.3283064365386963e-10f;
}
static inline float fract(float x) { return x - std::floor(x); }

static inline void basis(V3 n, V3 &t, V3 &b) {
  float s = n.z >= 0 ? 1.f : -1.f;
  float a = -1.f / (s + n.z), c = n.x * n.y * a;
  t = {1 + s * n.x * n.x * a, s * c, -s * n.x};
  b = {c, s + n.y * n.y * a, -n.y};
}

// ---- Rays ----------------------------------------------------------------------------------

struct Hit { uint32_t tri; float t, u, v; bool back; V3 tint; };

/** The first solid surface along a ray; glass tints it and lets it through. */
static bool trace(V3 o, V3 d, float tmin, float tmax, Hit &h) {
  h.tint = {1, 1, 1};
  for (int k = 0; k < 6; k++) {
    RTCRayHit r;
    r.ray.org_x = o.x; r.ray.org_y = o.y; r.ray.org_z = o.z;
    r.ray.dir_x = d.x; r.ray.dir_y = d.y; r.ray.dir_z = d.z;
    r.ray.tnear = tmin; r.ray.tfar = tmax; r.ray.time = 0; r.ray.mask = 1; r.ray.flags = 0; r.ray.id = 0;
    r.hit.geomID = RTC_INVALID_GEOMETRY_ID; r.hit.instID[0] = RTC_INVALID_GEOMETRY_ID;
    rtcIntersect1(scene, &r);
    if (r.hit.geomID == RTC_INVALID_GEOMETRY_ID) return false;
    uint32_t t = r.hit.primID;
    if (triFlag[t] & GLASS) {
      h.tint = h.tint * triAlb[t];
      tmin = r.ray.tfar + 1e-3f;
      continue;
    }
    h.tri = t; h.t = r.ray.tfar; h.u = r.hit.u; h.v = r.hit.v;
    h.back = r.hit.Ng_x * d.x + r.hit.Ng_y * d.y + r.hit.Ng_z * d.z > 0;
    return true;
  }
  return false;
}

/** How much light gets through between two points: 0 blocked, 1 clear, less through glass. */
static V3 visible(V3 o, V3 d, float dist) {
  Hit h;
  if (trace(o, d, 1e-3f, dist, h)) return {0, 0, 0};
  return h.tint;
}

/** Light arriving from outside the ship along a direction (planet, stars), without the discs. */
static V3 environment(uint32_t g) { return envBase[g]; }

// ---- The lightmap --------------------------------------------------------------------------

struct Texel { V3 p, n, ng; float valid; uint32_t used; float ao; };
static std::vector<Texel> texels;
static std::vector<std::vector<V3>> light; // [group][texel]: irradiance / pi, all bounces so far

/** Light leaving the surface a ray hit, per group. */
static inline void leaving(const Hit &h, V3 *out, const std::vector<std::vector<V3>> &from) {
  uint32_t f = triFlag[h.tri];
  const Tri &t = tris[h.tri];
  float w = 1 - h.u - h.v;
  uint32_t eg = (f >> 8) & 255;
  if (h.back && !(f & TWO_SIDED)) return;
  if (!(f & LAMP)) out[eg] += triEmi[h.tri] * h.tint;
  if (f & NO_LIGHTMAP) return;
  V3 a = triAlb[h.tri] * h.tint;
  auto at = [&](float u, float v) {
    int x = std::min((int)W - 1, std::max(0, (int)u)), y = std::min((int)H - 1, std::max(0, (int)v));
    return (size_t)y * W + x;
  };
  if (f & PER_VERTEX) {
    size_t ia = at(verts[t.a].u, verts[t.a].v), ib = at(verts[t.b].u, verts[t.b].v), ic = at(verts[t.c].u, verts[t.c].v);
    for (uint32_t g = 0; g < G; g++) out[g] += (from[g][ia] * w + from[g][ib] * h.u + from[g][ic] * h.v) * a;
    return;
  }
  size_t i = at(verts[t.a].u * w + verts[t.b].u * h.u + verts[t.c].u * h.v,
                verts[t.a].v * w + verts[t.b].v * h.u + verts[t.c].v * h.v);
  for (uint32_t g = 0; g < G; g++) out[g] += from[g][i] * a;
}

struct Gathered { std::vector<V3> e; V3 l1; float l0; };

/**
 * Light straight from the lamps at a point. With a normal: irradiance / pi. Without (probes):
 * adds to SH coefficients through `add`.
 */
static void direct(V3 p, V3 n, bool surface, uint32_t seed, float quality,
                   const std::function<void(uint32_t g, V3 radianceTimesOmega, V3 w)> &add) {
  uint32_t s = seed;
  for (const Area &l : areas) {
    V3 to = l.c - p;
    V3 ln = cross(l.u, l.v);
    float area = 4 * len(ln);
    ln = norm(ln);
    if (surface && dot(to, n) + std::fabs(dot(l.u, n)) + std::fabs(dot(l.v, n)) <= 0) { s++; continue; }
    if (!l.twoSided && dot(to, ln) >= 0) { s++; continue; }
    // How near the lamp's nearest point is: long thin strips need many samples up close.
    float lu = std::max(1e-5f, len(l.u)), lv = std::max(1e-5f, len(l.v));
    V3 uu = l.u * (1 / lu), vv = l.v * (1 / lv), back = p - l.c;
    float pu = dot(back, uu), pv = dot(back, vv), pn = dot(back, ln);
    float du = std::max(0.f, std::fabs(pu) - lu), dv = std::max(0.f, std::fabs(pv) - lv);
    float near2 = std::max(1e-4f, du * du + dv * dv + pn * pn), near = std::sqrt(near2);
    // What it could give at most: the part of it within reach.
    float estimate = lum(l.rgb) * std::min(4 * lu * lv, 4 * std::min(lu, near * 1.5f) * std::min(lv, near * 1.5f)) / near2;
    if (estimate < 0.004f) { s++; continue; }
    // Enough samples to see whether something is in the way; where part of the lamp is hidden (by its
    // own frame, as high up on the walls), many more: a few give blotches.
    int sideU = std::max(estimate < 0.05f ? 3 : 4, std::min(28, (int)std::ceil(2 * lu / near * 2.2f * quality)));
    int sideV = std::max(3, std::min(8, (int)std::ceil(2 * lv / near * 2.2f * quality)));
    if (estimate < 0.02f) { sideU = std::min(sideU, 3); sideV = 2; }
    float r1 = hashF(s * 2654435761u + 17), r2 = hashF(s * 2246822519u + 71);
    s = s * 1664525u + 1013904223u;
    static thread_local std::vector<std::pair<V3, V3>> got;
    for (int round = 0; round < 2; round++) {
      got.clear();
      int hidden = 0;
      float inv = 1.f / (sideU * sideV);
      for (int i = 0; i < sideU; i++)
        for (int j = 0; j < sideV; j++) {
          float a = (i + fract(r1 + 0.61803f * j)) / sideU * 2 - 1, b = (j + fract(r2 + 0.754877f * i)) / sideV * 2 - 1;
          V3 q = l.c + l.u * a + l.v * b, w = q - p;
          float dist = len(w);
          if (dist < 1e-4f) continue;
          w = w * (1 / dist);
          float cs = surface ? dot(w, n) : 1.f;
          float cl = -dot(w, ln);
          if (l.twoSided) cl = std::fabs(cl);
          if (cs <= 0 || cl <= 0) continue;
          V3 vis = visible(p, w, dist - 2e-3f);
          if (vis.x + vis.y + vis.z <= 0) { hidden++; continue; }
          got.push_back({l.rgb * vis * (cl * area * inv / std::max(dist * dist, 1e-3f)), w});
        }
      if (got.empty() || !hidden) break;
      sideU = std::max(sideU, estimate < 0.02f ? 6 : (int)(8 * quality));
      sideV = std::max(sideV, estimate < 0.02f ? 4 : (int)(6 * quality));
    }
    for (const auto &q : got) add(l.group, q.first, q.second);
  }
  for (const Spot &l : spots) {
    for (int i = 0; i < 4; i++) {
      float a = 2 * PI * hashF(s * 31 + i * 7 + 3), r = l.radius * std::sqrt(hashF(s * 57 + i * 13 + 5));
      V3 t, b; basis(l.d, t, b);
      V3 q = l.p + t * (r * std::cos(a)) + b * (r * std::sin(a)), w = q - p;
      float dist = len(w); w = w * (1 / dist);
      float cs = surface ? dot(w, n) : 1.f, cd = -dot(w, l.d);
      if (cs <= 0 || cd <= l.cosOut) continue;
      float f = std::min(1.f, (cd - l.cosOut) / std::max(1e-4f, l.cosIn - l.cosOut));
      f = f * f * (3 - 2 * f);
      V3 vis = visible(p, w, dist - 2e-3f);
      add(l.group, l.rgb * vis * (f / (4 * std::max(0.01f, dist * dist))), w);
    }
    s = s * 1664525u + 1013904223u;
  }
  for (const Disc &l : discs) {
    if (surface && dot(l.dir, n) < -0.6f) continue;
    V3 t, b; basis(l.dir, t, b);
    // A planet fills much of a window: where only part of it shows, a few looks give blotches.
    bool wide = l.cosRad < 0.99f;
    int k = wide ? 40 : 12;
    float omega = 2 * PI * (1 - l.cosRad);
    std::vector<std::pair<V3, V3>> seen;
    for (int round = 0; round < 2; round++) {
      seen.clear();
      int clear = 0;
      for (int i = 0; i < k; i++) {
        float u = fract((i + 0.5f) / k + hashF(s * 91 + 1)), v = fract(radical2(i) + hashF(s * 37 + 2));
        float c = 1 - u * (1 - l.cosRad), sn = std::sqrt(std::max(0.f, 1 - c * c));
        V3 w = t * (sn * std::cos(2 * PI * v)) + b * (sn * std::sin(2 * PI * v)) + l.dir * c;
        if (surface && dot(w, n) <= 0) { clear++; continue; }
        V3 vis = visible(p, w, 1e4f);
        if (vis.x + vis.y + vis.z <= 0) continue;
        clear++;
        seen.push_back({l.rgb * vis * (omega / k), w});
      }
      if (!wide || seen.empty() || clear == k) break;
      k = (int)(200 * quality);
    }
    for (const auto &q : seen) add(l.group, q.first, q.second);
    s = s * 1664525u + 1013904223u;
  }
}

static void parallel(size_t n, size_t chunk, const std::function<void(size_t, size_t)> &fn) {
  std::atomic<size_t> next{0};
  const char* wanted = std::getenv("BAKER_THREADS");
  unsigned k = wanted ? std::max(1, std::atoi(wanted)) : std::max(1u, std::thread::hardware_concurrency());
  std::vector<std::thread> pool;
  for (unsigned i = 0; i < k; i++)
    pool.emplace_back([&] {
      for (;;) {
        size_t a = next.fetch_add(chunk);
        if (a >= n) return;
        fn(a, std::min(n, a + chunk));
      }
    });
  for (auto &t : pool) t.join();
}

/** Marks which texel lies on which triangle, with its place in the ship. */
static void rasterise() {
  texels.assign((size_t)W * H, Texel{});
  std::vector<float> best((size_t)W * H, 1e9f), high((size_t)W * H, -1e9f);
  for (const Point &q : points) {
    Texel &t = texels[q.texel];
    t.p = q.p; t.n = t.ng = norm(q.n); t.valid = 1; t.used = 2; t.ao = 1;
    best[q.texel] = -1;
  }
  for (size_t k = 0; k < tris.size(); k++) {
    if (triFlag[k] & (NO_LIGHTMAP | PER_VERTEX | NO_RASTER)) continue;
    const Vert &A = verts[tris[k].a], &B = verts[tris[k].b], &C = verts[tris[k].c];
    float minx = std::min({A.u, B.u, C.u}) - 1, maxx = std::max({A.u, B.u, C.u}) + 1;
    float miny = std::min({A.v, B.v, C.v}) - 1, maxy = std::max({A.v, B.v, C.v}) + 1;
    float det = (B.v - C.v) * (A.u - C.u) + (C.u - B.u) * (A.v - C.v);
    if (std::fabs(det) < 1e-9f) continue;
    V3 ng = norm(cross(B.p - A.p, C.p - A.p));
    for (int y = std::max(0, (int)miny); y <= std::min((int)H - 1, (int)maxy); y++)
      for (int x = std::max(0, (int)minx); x <= std::min((int)W - 1, (int)maxx); x++) {
        float px = x + 0.5f, py = y + 0.5f;
        float a = ((B.v - C.v) * (px - C.u) + (C.u - B.u) * (py - C.v)) / det;
        float b = ((C.v - A.v) * (px - C.u) + (A.u - C.u) * (py - C.v)) / det;
        float c = 1 - a - b;
        // Texels that only touch the triangle use its nearest point.
        float ca = std::max(0.f, a), cb = std::max(0.f, b), cc = std::max(0.f, c), s = ca + cb + cc;
        ca /= s; cb /= s; cc /= s;
        float qx = A.u * ca + B.u * cb + C.u * cc, qy = A.v * ca + B.v * cb + C.v * cc;
        float d = std::max(std::fabs(qx - px), std::fabs(qy - py));
        if (d > 0.72f) continue;
        size_t i = (size_t)y * W + x;
        // Texels inside a triangle beat ones that only touch it; then the surface in front wins.
        float up = A.h * ca + B.h * cb + C.h * cc;
        // Far along the sheet a place is only known to a few ten-thousandths of a texel: less than that
        // is no distance, or a long thin face loses some of its texels to whatever lies behind it.
        if (d < 4e-3f) d = 0;
        if (d > best[i] || (d == best[i] && up <= high[i])) continue;
        best[i] = d;
        high[i] = up;
        Texel &t = texels[i];
        t.ao = 1;
        t.p = A.p * ca + B.p * cb + C.p * cc;
        t.n = norm(A.n * ca + B.n * cb + C.n * cc);
        t.ng = dot(ng, t.n) < 0 ? ng * -1 : ng;
        t.valid = 1;
        t.used = 1;
      }
  }
}

static std::vector<std::vector<float>> noisy; // [group][texel]: how uncertain the gathered light is (variance)
static std::vector<V3> dirL1; // luminance-weighted direction, per texel
static std::vector<float> dirL0;

static void addDirection(size_t i, V3 c, V3 w) {
  float y = lum(c);
  dirL0[i] += 0.25f * y;
  dirL1[i] += w * (0.5f * y);
}

static void directPass(float quality) {
  parallel((size_t)W * H, 2048, [&](size_t a, size_t b) {
    for (size_t i = a; i < b; i++) {
      Texel &t = texels[i];
      if (!t.used) continue;
      V3 o = t.p + t.ng * 2e-3f;
      direct(o, t.n, true, hashU((uint32_t)i + 1), quality, [&](uint32_t g, V3 c, V3 w) {
        light[g][i] += c * (dot(w, t.n) / PI);
        if (g == 0) addDirection(i, c, w);
      });
    }
  });
}

/** One bounce: gathers what `from` says leaves the surfaces around each texel. */
static void gather(const std::vector<std::vector<V3>> &from, std::vector<std::vector<V3>> &to,
                   int rays, bool last) {
  parallel((size_t)W * H, 1024, [&](size_t a, size_t b) {
    std::vector<V3> got(G), sum(G);
    std::vector<double> squares(G);
    for (size_t i = a; i < b; i++) {
      Texel &t = texels[i];
      if (!t.used) continue;
      std::fill(squares.begin(), squares.end(), 0.0);
      V3 tx, ty; basis(t.n, tx, ty);
      V3 o = t.p + t.ng * 2e-3f;
      float r1 = hashF((uint32_t)i * 2 + 1), r2 = hashF((uint32_t)i * 2 + 2);
      std::fill(sum.begin(), sum.end(), V3{});
      int back = 0;
      float closed = 0;
      for (int k = 0; k < rays; k++) {
        float u = fract((k + 0.5f) / rays + r1), v = fract(radical2(k) + r2);
        float r = std::sqrt(u), z = std::sqrt(std::max(0.f, 1 - u));
        V3 d = tx * (r * std::cos(2 * PI * v)) + ty * (r * std::sin(2 * PI * v)) + t.n * z;
        float below = dot(d, t.ng);
        if (below < 0.001f) d = norm(d - t.ng * (2 * below - 0.01f));
        std::fill(got.begin(), got.end(), V3{});
        Hit h;
        if (trace(o, d, 1e-3f, 1e4f, h)) {
          if (h.back && !(triFlag[h.tri] & TWO_SIDED) && h.t < 0.4f) back++;
          closed += 1 - std::min(1.f, h.t / 0.4f);
          leaving(h, got.data(), from);
          for (uint32_t g = 0; g < G; g++) {
            float y = lum(got[g]), most = 2.5f;
            if (y > most) got[g] = got[g] * (most / y);
          }
        } else {
          for (uint32_t g = 0; g < G; g++) got[g] += environment(g) * h.tint;
        }
        for (uint32_t g = 0; g < G; g++) { sum[g] += got[g]; float y = lum(got[g]); squares[g] += (double)y * y; }
        // Radiance times solid angle for a cosine-weighted ray is L * pi / (N cos).
        if (last && z > 0.02f) addDirection(i, got[0] * (PI / (rays * z)), d);
      }
      for (uint32_t g = 0; g < G; g++) {
        to[g][i] = sum[g] * (1.f / rays);
        if (last) {
          float mean = lum(to[g][i]);
          // Evenly spread rays do better than chance: about half the variance of random ones.
          noisy[g][i] = (float)std::max(0.0, squares[g] / rays - (double)mean * mean) / rays * 0.5f;
        }
      }
      if (last && back > rays * 0.35f) t.valid = 0;
      if (last) t.ao = 1 - closed / rays;
    }
  });
}

/**
 * Texels `slack` times brighter or darker than all their neighbours are sampling accidents: pull
 * them in. Only the wild ones: pulling in ordinary noise clots it into patches.
 */
static void despeckle(std::vector<std::vector<V3>> &map, float slack) {
  for (uint32_t g = 0; g < G; g++) {
    std::vector<V3> src = map[g];
    parallel(H, 16, [&](size_t y0, size_t y1) {
      for (size_t y = y0; y < y1; y++)
        for (size_t x = 0; x < W; x++) {
          size_t i = y * W + x;
          const Texel &t = texels[i];
          if (t.used != 1 || t.valid == 0) continue;
          float around[8];
          int k = 0;
          for (int dy = -1; dy <= 1; dy++)
            for (int dx = -1; dx <= 1; dx++) {
              int nx = (int)x + dx, ny = (int)y + dy;
              if ((!dx && !dy) || nx < 0 || ny < 0 || nx >= (int)W || ny >= (int)H) continue;
              size_t j = (size_t)ny * W + nx;
              const Texel &q = texels[j];
              if (q.used != 1 || q.valid == 0 || dot(q.n, t.n) < 0.8f || len(q.p - t.p) > 0.3f) continue;
              around[k++] = lum(src[j]);
            }
          if (k < 4) continue;
          std::sort(around, around + k);
          float hi = around[k - 2] * slack + 1e-4f, lo = around[1] / slack, y0l = lum(src[i]);
          if (y0l > hi) map[g][i] = src[i] * (hi / y0l);
          else if (y0l < lo && y0l > 1e-6f) map[g][i] = src[i] * (lo / y0l);
        }
    });
  }
}

/**
 * Smooths noise between texels of the same surface, in widening steps. Real changes in light
 * (shadow edges, contact shadows) are kept: neighbours that differ a lot count for little.
 */
static void smooth(std::vector<std::vector<V3>> &map, int rounds, float keep) {
  for (int round = 0; round < rounds; round++) {
    int step = 1 << round;
    for (uint32_t g = 0; g < G; g++) {
      std::vector<V3> src = map[g];
      parallel(H, 16, [&](size_t y0, size_t y1) {
        for (size_t y = y0; y < y1; y++)
          for (size_t x = 0; x < W; x++) {
            size_t i = y * W + x;
            const Texel &t = texels[i];
            if (t.used != 1 || t.valid == 0) continue;
            float here = lum(src[i]);
            V3 s{};
            float w = 0;
            for (int dy = -2; dy <= 2; dy++)
              for (int dx = -2; dx <= 2; dx++) {
                int nx = (int)x + dx * step, ny = (int)y + dy * step;
                if (nx < 0 || ny < 0 || nx >= (int)W || ny >= (int)H) continue;
                size_t j = (size_t)ny * W + nx;
                const Texel &q = texels[j];
                if (q.used != 1 || q.valid == 0 || dot(q.n, t.n) < 0.95f) continue;
                V3 d = q.p - t.p;
                if (std::fabs(dot(d, t.n)) > 0.02f + 0.1f * len(d) || len(d) > 0.6f) continue;
                float diff = std::fabs(lum(src[j]) - here) / (0.5f * (lum(src[j]) + here) + 0.01f);
                static const float K[3] = {0.375f, 0.25f, 0.0625f};
                float k = K[std::abs(dx)] * K[std::abs(dy)] * std::exp(-diff * diff * keep);
                s += src[j] * k;
                w += k;
              }
            if (w > 0) map[g][i] = s * (1 / w);
          }
      });
    }
  }
}

/** Whether two texels belong to the same piece of surface, near enough to share their light. */
static inline bool together(const Texel &t, const Texel &q, float far) {
  if (q.used != 1 || q.valid == 0 || dot(q.n, t.n) < 0.95f) return false;
  V3 d = q.p - t.p;
  float l = len(d);
  return l < far && std::fabs(dot(d, t.n)) < 0.02f + 0.1f * l;
}

/**
 * Cleans up the gathered light. Each texel knows how uncertain it is, so differences smaller than
 * the noise are averaged away over a widening area and larger ones (contact shadows, the edges of
 * light) are kept. Then the colour alone is smoothed further: the eye forgives soft colour, not
 * coloured blotches.
 */
static void clean(std::vector<std::vector<V3>> &map) {
  static const float K[3] = {0.375f, 0.25f, 0.0625f};
  for (uint32_t g = 0; g < G; g++) {
    std::vector<float> &var = noisy[g];
    for (int round = 0; round < 5; round++) {
      int step = 1 << round;
      std::vector<V3> src = map[g];
      std::vector<float> v0 = var;
      parallel(H, 8, [&](size_t y0, size_t y1) {
        for (size_t y = y0; y < y1; y++)
          for (size_t x = 0; x < W; x++) {
            size_t i = y * W + x;
            const Texel &t = texels[i];
            if (t.used != 1 || t.valid == 0) continue;
            float vb = 0, wb = 0;
            for (int dy = -1; dy <= 1; dy++)
              for (int dx = -1; dx <= 1; dx++) {
                int nx = (int)x + dx, ny = (int)y + dy;
                if (nx < 0 || ny < 0 || nx >= (int)W || ny >= (int)H) continue;
                size_t j = (size_t)ny * W + nx;
                if (texels[j].used != 1 || texels[j].valid == 0) continue;
                float k = (dx ? 0.5f : 1.f) * (dy ? 0.5f : 1.f);
                vb += v0[j] * k; wb += k;
              }
            float here = lum(src[i]), sigma = 2.2f * std::sqrt(vb / std::max(wb, 1e-6f)) + 0.006f * here + 1e-5f;
            V3 s{}; float w = 0, w2 = 0;
            for (int dy = -2; dy <= 2; dy++)
              for (int dx = -2; dx <= 2; dx++) {
                int nx = (int)x + dx * step, ny = (int)y + dy * step;
                if (nx < 0 || ny < 0 || nx >= (int)W || ny >= (int)H) continue;
                size_t j = (size_t)ny * W + nx;
                if (!together(t, texels[j], 0.9f)) continue;
                float k = K[std::abs(dx)] * K[std::abs(dy)] * std::exp(-std::fabs(lum(src[j]) - here) / sigma);
                s += src[j] * k; w += k; w2 += k * k * v0[j];
              }
            if (w > 0) { map[g][i] = s * (1 / w); var[i] = w2 / (w * w); }
          }
      });
    }
    for (int round = 0; round < 4; round++) {
      int step = 2 << round;
      std::vector<V3> src = map[g];
      parallel(H, 8, [&](size_t y0, size_t y1) {
        for (size_t y = y0; y < y1; y++)
          for (size_t x = 0; x < W; x++) {
            size_t i = y * W + x;
            const Texel &t = texels[i];
            if (t.used != 1 || t.valid == 0) continue;
            float here = lum(src[i]);
            V3 s{};
            for (int dy = -2; dy <= 2; dy++)
              for (int dx = -2; dx <= 2; dx++) {
                int nx = (int)x + dx * step, ny = (int)y + dy * step;
                if (nx < 0 || ny < 0 || nx >= (int)W || ny >= (int)H) continue;
                size_t j = (size_t)ny * W + nx;
                if (!together(t, texels[j], 1.1f)) continue;
                s += src[j] * (K[std::abs(dx)] * K[std::abs(dy)]);
              }
            float y1l = lum(s);
            if (y1l > 1e-7f) map[g][i] = s * (here / y1l);
          }
      });
    }
  }
}

/**
 * Smooths where the light comes from. It changes slowly across a surface, so its sampling noise
 * can go without losing anything, and the sheets then survive compression much better.
 */
static void smoothDir(std::vector<V3> &l1, std::vector<float> &l0) {
  static const float K[3] = {0.375f, 0.25f, 0.0625f};
  for (int round = 0; round < 4; round++) {
    int step = 1 << round;
    std::vector<V3> a = l1;
    std::vector<float> b = l0;
    parallel(H, 8, [&](size_t y0, size_t y1) {
      for (size_t y = y0; y < y1; y++)
        for (size_t x = 0; x < W; x++) {
          size_t i = y * W + x;
          const Texel &t = texels[i];
          if (t.used != 1 || t.valid == 0) continue;
          V3 s{};
          float s0 = 0, w = 0;
          for (int dy = -2; dy <= 2; dy++)
            for (int dx = -2; dx <= 2; dx++) {
              int nx = (int)x + dx * step, ny = (int)y + dy * step;
              if (nx < 0 || ny < 0 || nx >= (int)W || ny >= (int)H) continue;
              size_t j = (size_t)ny * W + nx;
              if (!together(t, texels[j], 0.7f)) continue;
              float k = K[std::abs(dx)] * K[std::abs(dy)];
              s += a[j] * k; s0 += b[j] * k; w += k;
            }
          if (w > 0) { l1[i] = s * (1 / w); l0[i] = s0 / w; }
        }
    });
  }
}

/** Spreads light into empty and buried texels from their neighbours, so edges don't go dark. */
static void dilate(std::vector<std::vector<V3>> &maps, std::vector<V3> &dir, std::vector<float> &ao, std::vector<uint8_t> &ok, int steps) {
  for (int k = 0; k < steps; k++) {
    std::vector<uint8_t> was = ok;
    for (int y = 0; y < (int)H; y++)
      for (int x = 0; x < (int)W; x++) {
        size_t i = (size_t)y * W + x;
        if (was[i]) continue;
        if (texels[i].used == 2) continue; // corner points are mended by the caller
        float w = 0, o = 0; V3 d{};
        std::vector<V3> s(maps.size());
        for (int dy = -1; dy <= 1; dy++)
          for (int dx = -1; dx <= 1; dx++) {
            int nx = x + dx, ny = y + dy;
            if (nx < 0 || ny < 0 || nx >= (int)W || ny >= (int)H) continue;
            size_t j = (size_t)ny * W + nx;
            if (!was[j] || texels[j].used == 2) continue;
            float kf = dx && dy ? 0.7f : 1.f;
            for (size_t g = 0; g < maps.size(); g++) s[g] += maps[g][j] * kf;
            d += dir[j] * kf; o += ao[j] * kf; w += kf;
          }
        if (w > 0) {
          for (size_t g = 0; g < maps.size(); g++) maps[g][i] = s[g] * (1 / w);
          dir[i] = d * (1 / w);
          ao[i] = o / w;
          ok[i] = 1;
        }
      }
  }
}

// ---- Reflection probes ---------------------------------------------------------------------

static V3 octaDir(float u, float v) {
  float x = u * 2 - 1, y = v * 2 - 1, z = 1 - std::fabs(x) - std::fabs(y);
  if (z < 0) {
    float ox = x;
    x = (1 - std::fabs(y)) * (ox >= 0 ? 1 : -1);
    y = (1 - std::fabs(ox)) * (y >= 0 ? 1 : -1);
  }
  return norm({x, y, z});
}
static void octaUv(V3 d, float &u, float &v) {
  float s = 1 / (std::fabs(d.x) + std::fabs(d.y) + std::fabs(d.z));
  float x = d.x * s, y = d.y * s;
  if (d.z < 0) {
    float ox = x;
    x = (1 - std::fabs(y)) * (ox >= 0 ? 1 : -1);
    y = (1 - std::fabs(ox)) * (y >= 0 ? 1 : -1);
  }
  u = x * 0.5f + 0.5f; v = y * 0.5f + 0.5f;
}

template <class T> static void rd(FILE *f, std::vector<T> &v, size_t n) {
  v.resize(n);
  if (n && fread(v.data(), sizeof(T), n, f) != n) { fprintf(stderr, "short read\n"); exit(1); }
}

int main(int argc, char **argv) {
  if (argc < 3) { fprintf(stderr, "baker scene.bin out.bin [bounces] [gather] [direct quality]\n"); return 1; }
  int bounces = argc > 3 ? atoi(argv[3]) : 4;
  int rays = argc > 4 ? atoi(argv[4]) : 192;
  float quality = argc > 5 ? (float)atof(argv[5]) : 1.f;
  FILE *f = fopen(argv[1], "rb");
  if (!f) { perror(argv[1]); return 1; }
  uint32_t hd[13]; // …, nPoints
  if (fread(hd, 4, 13, f) != 13 || hd[0] != 0x31424D43u) { fprintf(stderr, "not a scene file\n"); return 1; }
  uint32_t nV = hd[1], nT = hd[2], nL = hd[3], nS = hd[4], nE = hd[5], nP = hd[6], nR = hd[7];
  G = hd[8]; W = hd[9]; H = hd[10]; reflRes = hd[11];
  rd(f, envBase, G);
  rd(f, verts, nV); rd(f, tris, nT); rd(f, triAlb, nT); rd(f, triEmi, nT); rd(f, triFlag, nT);
  rd(f, areas, nL); rd(f, spots, nS); rd(f, discs, nE);
  rd(f, points, hd[12]);
  std::vector<V3> probes, refl;
  rd(f, probes, nP); rd(f, refl, nR);
  fclose(f);
  for (Spot &s : spots) s.d = norm(s.d);
  for (Disc &s : discs) s.dir = norm(s.dir);

  auto t0 = std::chrono::steady_clock::now();
  auto secs = [&] { return std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count(); };

  RTCDevice dev = rtcNewDevice(nullptr);
  scene = rtcNewScene(dev);
  rtcSetSceneBuildQuality(scene, RTC_BUILD_QUALITY_HIGH);
  RTCGeometry geo = rtcNewGeometry(dev, RTC_GEOMETRY_TYPE_TRIANGLE);
  float *vb = (float *)rtcSetNewGeometryBuffer(geo, RTC_BUFFER_TYPE_VERTEX, 0, RTC_FORMAT_FLOAT3, 12, nV);
  for (uint32_t i = 0; i < nV; i++) { vb[i * 3] = verts[i].p.x; vb[i * 3 + 1] = verts[i].p.y; vb[i * 3 + 2] = verts[i].p.z; }
  uint32_t *ib = (uint32_t *)rtcSetNewGeometryBuffer(geo, RTC_BUFFER_TYPE_INDEX, 0, RTC_FORMAT_UINT3, 12, nT);
  for (uint32_t i = 0; i < nT; i++) {
    bool skip = triFlag[i] & NO_SHADOW;
    ib[i * 3] = tris[i].a; ib[i * 3 + 1] = skip ? tris[i].a : tris[i].b; ib[i * 3 + 2] = skip ? tris[i].a : tris[i].c;
  }
  rtcCommitGeometry(geo); rtcAttachGeometry(scene, geo); rtcReleaseGeometry(geo); rtcCommitScene(scene);

  size_t N = (size_t)W * H;
  dirL1.assign(N, {}); dirL0.assign(N, 0);
  light.assign(G, std::vector<V3>(N));
  noisy.assign(G, std::vector<float>(N, 0));
  if (N) rasterise();
  size_t used = 0;
  for (auto &t : texels) used += t.used;
  if (N) directPass(quality);
  if (N) despeckle(light, 1.3f);
  double tDirect = secs();

  // Radiosity: `light` grows by one bounce per pass; the last pass uses many more rays.
  std::vector<std::vector<V3>> lamps = light, bounced(G, std::vector<V3>(N));
  for (int b = 0; b < bounces && N; b++) {
    bool last = b == bounces - 1;
    gather(light, bounced, last ? rays : 40, last);
    if (last) { despeckle(bounced, 3.f); clean(bounced); }
    for (uint32_t g = 0; g < G; g++)
      for (size_t i = 0; i < N; i++) light[g][i] = lamps[g][i] + bounced[g][i];
  }
  if (N) smooth(light, 1, 60.f);
  if (N) smoothDir(dirL1, dirL0);
  double tBounce = secs();

  std::vector<V3> dir(N);
  std::vector<uint8_t> ok(N);
  for (size_t i = 0; i < N; i++) {
    ok[i] = texels[i].used && texels[i].valid > 0;
    dir[i] = dirL1[i] * (1.f / std::max(1e-5f, 2 * dirL0[i])); // d / 2, each part within -1..1
  }
  std::vector<std::vector<V3>> full = light; // before filling buried texels: for the probes
  // Stored so that light on a surface facing n is A * (1 + d.n), whatever n turns out to be.
  std::vector<float> ao(N, 1);
  for (size_t i = 0; i < N; i++) {
    float k = 1 / std::max(0.35f, 1 + 2 * dot(dir[i], texels[i].n));
    for (uint32_t g = 0; g < G; g++) light[g][i] = light[g][i] * k;
    ao[i] = texels[i].ao;
  }
  dilate(light, dir, ao, ok, 10);

  // ---- Probes: spherical harmonics, bands 0 and 1, per colour and group
  std::vector<float> sh((size_t)nP * G * 12);
  std::vector<uint8_t> probeOk(nP, 1);
  parallel(nP, 4, [&](size_t a, size_t b) {
    std::vector<V3> got(G);
    for (size_t i = a; i < b; i++) {
      V3 p = probes[i];
      auto add = [&](uint32_t g, V3 c, V3 w) {
        float *q = &sh[(i * G + g) * 12];
        const float k0 = 0.25f / PI, k1 = 0.5f / PI; // so a + b.n is irradiance / pi
        q[0] += c.x * k0; q[1] += c.y * k0; q[2] += c.z * k0;
        q[3] += c.x * k1 * w.x; q[4] += c.y * k1 * w.x; q[5] += c.z * k1 * w.x;
        q[6] += c.x * k1 * w.y; q[7] += c.y * k1 * w.y; q[8] += c.z * k1 * w.y;
        q[9] += c.x * k1 * w.z; q[10] += c.y * k1 * w.z; q[11] += c.z * k1 * w.z;
      };
      direct(p, {0, 0, 1}, false, hashU((uint32_t)i + 9999), quality, add);
      const int M = 768;
      int back = 0;
      float r1 = hashF((uint32_t)i * 2 + 5), r2 = hashF((uint32_t)i * 2 + 6);
      for (int k = 0; k < M; k++) {
        float z = 1 - 2 * fract((k + 0.5f) / M + r1), r = std::sqrt(std::max(0.f, 1 - z * z));
        float v = 2 * PI * fract(radical2(k) + r2);
        V3 d{r * std::cos(v), r * std::sin(v), z};
        std::fill(got.begin(), got.end(), V3{});
        Hit h;
        if (trace(p, d, 1e-3f, 1e4f, h)) {
          if (h.back && !(triFlag[h.tri] & TWO_SIDED)) back++;
          leaving(h, got.data(), full);
        } else for (uint32_t g = 0; g < G; g++) got[g] += environment(g) * h.tint;
        for (uint32_t g = 0; g < G; g++) add(g, got[g] * (4 * PI / M), d);
      }
      if (back > M * 0.25f) probeOk[i] = 0;
    }
  });

  // ---- Reflections: octahedral maps, each rougher level blurred by the GGX lobe
  std::vector<std::vector<V3>> reflOut; // [probe * group * level]
  int levels = 0;
  for (uint32_t r = reflRes; r >= 8 && levels < 6; r /= 2) levels++;
  for (uint32_t k = 0; k < nR; k++) {
    std::vector<std::vector<V3>> base(G, std::vector<V3>((size_t)reflRes * reflRes));
    parallel(reflRes, 4, [&](size_t y0, size_t y1) {
      std::vector<V3> got(G);
      for (size_t y = y0; y < y1; y++)
        for (size_t x = 0; x < reflRes; x++) {
          std::fill(got.begin(), got.end(), V3{});
          // Several looks per point: with one, a thin line seen at a slant comes out as dots.
          const int A = 4;
          for (int i = 0; i < A * A; i++) {
            V3 d = octaDir((x + (i % A + 0.5f) / A) / reflRes, (y + (i / A + 0.5f) / A) / reflRes);
            Hit h;
            if (trace(refl[k], d, 1e-3f, 1e4f, h)) {
              leaving(h, got.data(), full);
              uint32_t fl = triFlag[h.tri];
              if (fl & LAMP) got[(fl >> 8) & 255] += triEmi[h.tri] * h.tint;
            } else {
              for (uint32_t g = 0; g < G; g++) got[g] += environment(g) * h.tint;
              // A small bright sun would turn into fireflies in the blurred levels: keep it modest.
              // And the planet lights the room far more than it shows: a table by the window must
              // mirror the dim one that is seen through the glass (src/render/sky.ts), not a white glare.
              for (const Disc &l : discs) if (dot(l.dir, d) > l.cosRad) {
                float top = std::max(1e-3f, std::max(l.rgb.x, std::max(l.rgb.y, l.rgb.z)));
                got[l.group] += l.rgb * h.tint * (l.cosRad < 0.99f ? 0.03f : std::min(1.f, 12.f / top));
              }
            }
          }
          for (uint32_t g = 0; g < G; g++) base[g][y * reflRes + x] = got[g] * (1.f / (A * A));
        }
    });
    for (uint32_t g = 0; g < G; g++) {
      for (int m = 0; m < levels; m++) {
        uint32_t r = reflRes >> m;
        std::vector<V3> out((size_t)r * r);
        float rough = (float)m / (levels - 1), al = std::max(0.002f, rough * rough);
        parallel(r, 4, [&](size_t y0, size_t y1) {
          for (size_t y = y0; y < y1; y++)
            for (size_t x = 0; x < r; x++) {
              V3 n = octaDir((x + 0.5f) / r, (y + 0.5f) / r);
              if (m == 0) { out[y * r + x] = base[g][y * reflRes + x]; continue; }
              V3 tx, ty; basis(n, tx, ty);
              V3 s{}; float w = 0;
              const int K = 220;
              float r1 = hashF((uint32_t)(y * r + x) * 3 + m), r2 = hashF((uint32_t)(y * r + x) * 3 + m + 77);
              for (int i = 0; i < K; i++) {
                float u = fract((i + 0.5f) / K + r1), v = 2 * PI * fract(radical2(i) + r2);
                float ct = std::sqrt((1 - u) / (1 + (al * al - 1) * u)), st = std::sqrt(std::max(0.f, 1 - ct * ct));
                V3 hv = tx * (st * std::cos(v)) + ty * (st * std::sin(v)) + n * ct;
                V3 l = hv * (2 * dot(n, hv)) - n;
                float nl = dot(n, l);
                if (nl <= 0) continue;
                float ou, ov; octaUv(l, ou, ov);
                int px = std::min((int)reflRes - 1, (int)(ou * reflRes)), py = std::min((int)reflRes - 1, (int)(ov * reflRes));
                V3 c = base[g][(size_t)py * reflRes + px];
                float cap = 40; c = {std::min(c.x, cap), std::min(c.y, cap), std::min(c.z, cap)};
                s += c * nl; w += nl;
              }
              out[y * r + x] = s * (1 / std::max(1e-4f, w));
            }
        });
        reflOut.push_back(std::move(out));
      }
    }
  }

  FILE *o = fopen(argv[2], "wb");
  if (!o) { perror(argv[2]); return 1; }
  uint32_t out[8] = {0x31424F43u, W, H, G, nP, nR, reflRes, (uint32_t)levels};
  fwrite(out, 4, 8, o);
  for (uint32_t g = 0; g < G; g++) fwrite(light[g].data(), sizeof(V3), N, o);
  fwrite(dir.data(), sizeof(V3), N, o);
  fwrite(ao.data(), 4, N, o);
  fwrite(ok.data(), 1, N, o);
  fwrite(sh.data(), 4, sh.size(), o);
  fwrite(probeOk.data(), 1, nP, o);
  for (auto &m : reflOut) fwrite(m.data(), sizeof(V3), m.size(), o);
  fclose(o);
  printf("%ux%u, %zu texels, %u triangles, %u lamps: direct %.1f s, bounces %.1f s, total %.1f s\n", W, H, used, nT,
         nL, tDirect, tBounce - tDirect, secs());
  return 0;
}

// C3 is a separate translation unit. Reuse the A1 scene, curves, particle pool,
// stroke joins, sprite buffer and C ABI without editing the shared engine.
#include "../../src/core.cpp"

namespace {
constexpr int FILM = 8, RIPPLE = 9, STAR = 10, POLARIS = 11;
constexpr int CHILDREN = 28, MAX_BUBBLES = 80, MAX_RINGS = 96;
constexpr int NO_BURST = 1, NO_TRACE = 2; // controlled comparisons in verify.py
struct Bubble {
    V pos, prev;
    float age, life, radius, hue, from, arm, offset;
};
struct Ring {
    V pos;
    float age, radius, hue;
};
Bubble bubbles[MAX_BUBBLES];
Ring rings[MAX_RINGS];
Emitter foam;
Random bubbleRng, burstRng;
int nb, nr, mode, born, popped, bursts, children, overflow;
int orbiting, falling, released, landed;
V hitScale{1, 1};

// A bounded height field remembers every landing. The last grains are drawn
// individually so old dunes remain visible without occupying live particle slots.
struct Bed {
    static constexpr int N = 256, MAX_GRAINS = 3600;
    static constexpr float WIDTH = 1280.f / N, HEIGHT = 47;
    struct Grain { V pos; float phase, size; Color color; };
    Grain grains[MAX_GRAINS];
    int total = 0;
    float height[N]{};

    static int cell(float x) { return clamp(int(x / WIDTH), 0, N - 1); }
    static float shore(float x) {
        return 662 + 30 * cosf((x - 640) * .0081f) + 10 * sinf(.016f * x + .35f)
               + 4 * sinf(.042f * x) + 1.6f * sinf(.092f * x);
    }
    float surface(float x) const {
        float f = clamp(x / WIDTH - .5f, 0.f, float(N - 1));
        int i = int(f);
        return shore(x) - mix(height[i], height[min(i + 1, N - 1)], f - i);
    }
    void add(const Particle &p, Color color) {
        int center = cell(p.pos.x);
        // A smooth, saturating footprint, independent of subsequent frame rate.
        for (int i = max(0, center - 4); i <= min(N - 1, center + 4); ++i) {
            float k = .48f * sq(1 - .04f * sq(float(i - center)));
            height[i] += k * (1 - height[i] / HEIGHT);
        }
        auto &grain = grains[total % MAX_GRAINS];
        grain = {{p.pos.x, surface(p.pos.x)}, p.noise * 47, p.size, color};
        ++total;
    }
    int visible() const { return min(total, MAX_GRAINS); }
    void draw(float now) const;
} bed;

V spiral(float u, float arm, float now, float offset = 0) {
    // An inclined rotating plane. The two arms share one moving centre.
    float angle = 8.5f * (1 - u) + arm + .34f * sinf(.36f * now) + .17f;
    float r = 22 + u * (415 + 105 * u) + offset;
    V d = dir(angle) * r;
    return {640 + d.x + .12f * d.y + 19 * sinf(.57f * now),
            316 + .43f * d.y - .22f * d.x + 12 * cosf(.4f * now)};
}
Color tint(float hue) {
    Color c = spectrum(hue);
    return {sq(c.r), sq(c.g), sq(c.b), 1};
}
V bubblePos(const Bubble &b, float now) {
    float u = b.from + .44f * b.age / b.life;
    float phase = b.hue * TAU;
    return spiral(u, b.arm, now, b.offset) +
           V{22 * sinf(now + phase), 79 * sinf(2 * phase) + 14 * cosf(1.8f * now + phase)};
}
void birth() {
    if (nb == MAX_BUBBLES) { ++overflow; return; }
    auto &r = bubbleRng;
    auto &b = bubbles[nb++];
    ++born;
    b.age = 0;
    b.life = r.range(3.4f, 5.6f);
    b.radius = 10 + 38 * sq(r.next());
    if (born % 7 == 0) b.radius = 56 + 14 * r.next();
    b.hue = r.next();
    b.from = r.range(.11f, .55f);
    b.arm = (born % 2 ? PI : 0) + r.range(-.32f, .32f);
    b.offset = r.range(-31, 38);
    b.pos = b.prev = bubblePos(b, world.t);
}
float radius(const Bubble &b) {
    return b.radius * sat(b.age * 2.6f) * (1 + .035f * sinf(4 * b.age + 6 * b.hue));
}
void burst(const Bubble &b) {
    ++popped;
    if (mode & NO_BURST) return;
    ++bursts;
    float size = radius(b);
    if (nr < MAX_RINGS) rings[nr++] = {b.pos, 0, size, b.hue};
    else ++overflow;
    auto &r = burstRng;
    for (int j = 0; j < CHILDREN; ++j) {
        if (world.count == LIMIT) { ++overflow; continue; }
        V normal = dir(TAU * (b.hue + (j + r.next()) / CHILDREN));
        V x = b.pos + normal * (size * r.range(.68f, 1.f));
        V v = normal * r.range(62, 207) + (b.pos - b.prev) * 24;
        float s = j % 7 == 0 ? r.range(7, 14) : r.range(1.3f, 4.2f);
        world.particles[world.count++] = {x, x, v, 0, 4, s, b.hue + r.range(-.18f, .18f), GLINT};
        ++children;
        ++falling;
    }
}
bool touch(V at) {
    int hit = -1;
    float closest = 2;
    for (int i = 0; i < nb; ++i) {
        auto &b = bubbles[i];
        V delta = at - b.pos;
        float d = V{delta.x * hitScale.x, delta.y * hitScale.y}.mag() / (radius(b) + 9);
        if (d < 1 && d < closest) { closest = d; hit = i; }
    }
    if (hit < 0) return false;
    burst(bubbles[hit]);
    bubbles[hit] = bubbles[--nb];
    return true;
}

V orbitPos(const Particle &p, float now) {
    float u = p.age / p.life;
    float phase = p.noise * TAU;
    return spiral(u, p.vel.x, now, p.vel.y) +
           V{9 * sinf(phase + now), 25 * sinf(phase * 2 + now * .76f)};
}
void tickC3() {
    auto &w = world;
    w.t = ++w.step * DT;
    w.flow = sat(w.flow + (w.gain > 0 ? .55f : -.18f) * DT);
    for (int i = 0; i < nr;) {
        if ((rings[i].age += DT) >= .48f) rings[i] = rings[--nr];
        else ++i;
    }
    int n = foam.take(w.gain);
    for (int i = 0; i < n; ++i) birth();
    for (int i = 0; i < nb;) {
        auto &b = bubbles[i];
        b.prev = b.pos;
        b.age += DT;
        b.pos = bubblePos(b, w.t);
        if (b.age >= b.life) {
            burst(b);
            bubbles[i] = bubbles[--nb];
        } else ++i;
    }
    if (w.down) touch(w.target);

    auto &r = w.rnd;
    n = w.e.take(w.gain);
    for (int i = 0; i < n; ++i) {
        if (w.count == LIMIT) { ++overflow; continue; }
        auto &p = w.particles[w.count++];
        // The orbital phase and radial spread occupy the velocity slot until release.
        p.vel = {r.next() < .5f ? PI : 0, r.range(-38, 38)};
        p.age = 0;
        p.life = r.range(4.5f, 6.6f);
        p.noise = r.next();
        p.size = r.next() < .063f ? r.range(6, 17) : r.range(1.05f, 4.1f);
        p.sprite = DOT;
        p.pos = p.prev = orbitPos(p, w.t);
        ++orbiting;
    }
    float damping = expf(-w.e.drag * DT);
    for (int i = 0; i < w.count;) {
        auto &p = w.particles[i];
        p.prev = p.pos;
        p.age += DT;
        if (p.sprite == DOT) {
            p.pos = orbitPos(p, w.t);
            // Shed part of the stream along the orbit, preserving tangential velocity.
            if (p.noise < .20f && p.age >= p.life * (.28f + 3.4f * p.noise)) {
                p.vel = ((p.pos - p.prev) * 30).cap(175);
                p.sprite = GLINT;
                p.age = 0;
                p.life = 5;
                ++released;
                --orbiting;
                ++falling;
            } else if (p.age >= p.life) {
                --orbiting;
                p = w.particles[--w.count];
                continue;
            }
        } else {
            p.vel = (p.vel + w.e.gravity * DT) * damping;
            p.pos = p.pos + p.vel * DT;
            if (p.pos.x < 0 || p.pos.x > 1280) {
                p.pos.x = clamp(p.pos.x, 0.f, 1280.f);
                p.vel.x *= -.65f;
            }
            if (p.pos.y >= bed.surface(p.pos.x)) {
                ++landed;
                if (!(mode & NO_TRACE)) bed.add(p, tint(p.noise));
                --falling;
                p = w.particles[--w.count];
                continue;
            }
        }
        ++i;
    }
}

void Bed::draw(float now) const {
    auto &w = world;
    if (!total) return;
    // The light is driven by the stored height, including after emission stops.
    for (int j = 0; j < 3; ++j) {
        V last{};
        for (int i = 0; i < N; ++i) {
            float x = (i + .5f) * WIDTH;
            float y = surface(x);
            float a = sat(height[i] / 12) * sat(min(x, 1280 - x) / 45);
            V pos = {x, y + (j == 0 ? height[i] * .36f + 4 : j * 4.f)};
            Color c = tint(.45f + .30f * sinf(x * .009f + j * .46f) + j * .12f);
            // The wide glow would fold over at sharp turns of the height field.
            // Sample it with overlapping soft splats and join only the fine edges.
            if (!j) {
                if (i % 3 == 0) w.draw(pos, {36, 0}, 32 + .65f * height[i], HAZE, c, a * .24f);
            } else if (i) w.line(last, pos, 1.42f, c, a * .54f);
            last = pos;
        }
    }
    for (int i = 0; i < visible(); ++i) {
        const auto &g = grains[i];
        float depth = g.pos.y - surface(g.pos.x);
        float shine = .5f + .5f * sinf(2.6f * now + g.phase);
        float k = (.35f + .58f * shine) / (1 + depth * .072f);
        V pos = g.pos + V{0, 6 * sinf(g.phase) + 5 * sinf(4.7f * g.phase)};
        if (g.size > 7 && i % 3 == 0) {
            w.point(pos, g.size * (.45f + .6f * shine), STAR, rgb(0xffce7e), k * 1.32f);
            w.point(pos, 19, HAZE, g.color, k * .24f);
        } else w.point(pos, min(3.1f, g.size) * .88f, DOT, g.color, k);
    }
}
void sky(float now) {
    auto &w = world;
    Random r{49371};
    for (int i = 0; i < 1090; ++i) {
        float phase = r.next();
        V x = {r.range(-260, 1540), r.range(-330, 1020)};
        float k = r.next();
        float pulse = .55f + .39f * sinf(now * (1 + 2 * k) + phase * TAU);
        Color c = tint(.1f + .7f * phase);
        if (i < 47) w.point(x, 10 + 40 * k, HAZE, c, .071f * pulse);
        else if (i % 71 == 0) {
            w.point(x, 6 + 11 * k, GLINT, c, .82f * pulse);
            w.point(x, 24 + k * 10, HAZE, c, .16f * pulse);
        } else w.point(x, .84f + 1.68f * k, DOT, mix(c, Color{}, .33f), .8f * pulse);
    }
}
void trails(float now) {
    auto &w = world;
    for (int j = 0; j < 16; ++j) {
        float arm = (j % 2) * PI, phase = (j / 2) * 2.4f;
        V last{};
        for (int k = 0; k <= 158; ++k) {
            float u = k / 158.f;
            float wave = phase + now * .76f + 8 * u;
            V x = spiral(u, arm, now, 20 * sinf(wave));
            x.y += 11 * cosf(1.7f * wave);
            float intensity = (.6f + .33f * sinf(19 * u - 3 * now + phase)) * sat(9 * (1 - u));
            Color c = tint(.48f + .38f * u + .12f * sinf(phase + 7 * u) + arm * .10f);
            if (k) w.line(last, x, j < 4 ? 22 : 1.38f, c, intensity * (j < 4 ? .22f : .46f));
            last = x;
        }
    }
    V center = {640 + 19 * sinf(.57f * now), 316 + 12 * cosf(.4f * now)};
    w.point(center, 119, HAZE, rgb(0xff8855), .42f);
}
void drawDust(float alpha, float now) {
    auto &w = world;
    for (int i = 0; i < w.count; ++i) {
        auto &p = w.particles[i];
        V x = mix(p.prev, p.pos, alpha);
        float u = sat(p.age / p.life);
        bool orbit = p.sprite == DOT;
        float pulse = .67f + .33f * sinf(6 * now + 46 * p.noise);
        float size = p.size * (orbit ? w.e.sizeOverLifetime.at(u) : 1.2f - .45f * u);
        Color c = tint(orbit ? (.43f + .48f * u + .18f * p.noise + .10f * p.vel.x) : p.noise);
        c = mix(c, w.e.colorOverLifetime.at(u), .25f);
        if (p.size > 5) {
            bool gold = p.noise < .37f;
            if (gold) c = rgb(0xffc04c);
            w.point(x, size * 2.43f, HAZE, c, .35f * pulse);
            w.point(x, size * pulse, gold ? STAR : GLINT, c, 1.36f * pulse, .28f * sinf(now + 8 * p.noise));
        } else {
            w.point(x, size, DOT, c, 1.2f * pulse);
            if (!orbit) w.draw(x, p.vel * .04f, size * .55f, STREAK, c, .54f * pulse);
        }
    }
}
void drawFoam(float alpha, float now) {
    auto &w = world;
    for (int i = 0; i < nb; ++i) {
        const auto &b = bubbles[i];
        V x = mix(b.prev, b.pos, alpha);
        float r = radius(b);
        w.point(x, r * 1.67f, HAZE, tint(b.hue), .18f);
        w.point(x, r * 1.1f, FILM, {b.hue, now * .74f, r, 1}, 1);
        if (r > 27) {
            float k = .58f + .42f * sinf(now * 3 + 9 * b.hue);
            w.point(x - V{.54f, .73f} * r, r * (.14f + .19f * k), GLINT, rgb(0xffefe0), k);
        }
    }
    for (int i = 0; i < nr; ++i) {
        const auto &b = rings[i];
        float u = b.age / .48f;
        w.point(b.pos, b.radius * (1.12f + .55f * u), RIPPLE, tint(b.hue), sq(1 - u));
        w.point(b.pos, b.radius * 1.35f, HAZE, rgb(0xffb7d4), .86f * sq(1 - u));
    }
}
} // namespace

API void c3Reset(uint32_t seed, float rate, int flags) {
    reset(2, seed);
    foam = Emitter{};
    foam.rateOverTime = rate;
    bubbleRng.s = seed;
    burstRng.s = seed + 71;
    mode = flags;
    released = landed = bed.total = 0;
    std::fill_n(bed.height, Bed::N, 0.f);
    nb = nr = born = popped = bursts = children = overflow = orbiting = falling = 0;
    tune(1, 1, 1, 1);
}
API void c3Advance(int n) { for (int i = 0; i < n; ++i) tickC3(); }
API int c3Render(float alpha) {
    float now = world.t - (1 - alpha) * DT;
    world.ns = 0;
    sky(now);
    bed.draw(now);
    if (world.flow > 0) {
        world.light = world.flow;
        trails(now);
        world.light = 1;
    }
    drawDust(alpha, now);
    V center = {640 + 19 * sinf(.57f * now), 316 + 12 * cosf(.4f * now)};
    world.point(center, 53 + 4 * sinf(now * 3), POLARIS, rgb(0xffcd79), world.flow, .16f * sinf(.6f * now));
    drawFoam(alpha, now);
    return world.ns;
}
API int c3Count() { return nb + world.count; }
API int bubbleCount() { return nb; }
API int orbits() { return orbiting; }
API int rain() { return falling; }
API int births() { return born; }
API int pops() { return popped; }
API int events() { return bursts; }
API int fragments() { return children; }
API int shed() { return released; }
API int contacts() { return landed; }
API int deposits() { return bed.total; }
API int marks() { return bed.visible(); }
API float level(int i) { return i >= 0 && i < Bed::N ? bed.height[i] : 0; }
API void emission(int enabled) { world.gain = enabled ? 1 : 0; }
API void pointerScale(float x, float y) { hitScale = {x, y}; }
API int dropped() { return overflow; }
API float bubbleX(int i) { return (i >= 0 && i < nb) ? bubbles[i].pos.x : -1; }
API float bubbleY(int i) { return (i >= 0 && i < nb) ? bubbles[i].pos.y : -1; }
API float bubbleRadius(int i) { return (i >= 0 && i < nb) ? radius(bubbles[i]) : -1; }
API int tap(float x, float y) { return touch({x, y}); }

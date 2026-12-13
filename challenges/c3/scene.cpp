// C3 is a separate translation unit. Reuse the A1 scene, curves, particle pool,
// stroke joins, sprite buffer and C ABI without editing the shared engine.
#include "../../src/core.cpp"

namespace {
constexpr int FILM = 8, RIPPLE = 9, STAR = 10;
constexpr int CHILDREN = 28, MAX_BUBBLES = 80, MAX_RINGS = 96;
constexpr int NO_BURST = 1; // controlled comparison in verify.py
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
int orbiting, falling;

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
        float d = (at - b.pos).mag() / (radius(b) + 9);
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
        } else {
            p.vel = (p.vel + w.e.gravity * DT) * damping;
            p.pos = p.pos + p.vel * DT;
        }
        if (p.age >= p.life || p.pos.y > 700) {
            if (p.sprite == DOT) --orbiting;
            else --falling;
            p = w.particles[--w.count];
        } else ++i;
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
    V center = spiral(0, 0, now);
    w.point(center, 102, HAZE, rgb(0xff8855), .58f);
    w.point(center, 58, GLINT, rgb(0xffcd79), 1.4f, .18f);
    w.point(center, 29, STAR, rgb(0xffdb76), 1.28f, .18f);
}
void drawDust(float alpha, float now) {
    auto &w = world;
    for (int i = 0; i < w.count; ++i) {
        auto &p = w.particles[i];
        V x = mix(p.prev, p.pos, alpha);
        float u = p.age / p.life;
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
    nb = nr = born = popped = bursts = children = overflow = orbiting = falling = 0;
    tune(1, 1, 1, 1);
}
API void c3Advance(int n) { for (int i = 0; i < n; ++i) tickC3(); }
API int c3Render(float alpha) {
    float now = world.t - (1 - alpha) * DT;
    world.ns = 0;
    sky(now);
    trails(now);
    drawDust(alpha, now);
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
API int dropped() { return overflow; }
API float bubbleX(int i) { return (i >= 0 && i < nb) ? bubbles[i].pos.x : -1; }
API float bubbleY(int i) { return (i >= 0 && i < nb) ? bubbles[i].pos.y : -1; }
API float bubbleRadius(int i) { return (i >= 0 && i < nb) ? radius(bubbles[i]) : -1; }
API int tap(float x, float y) { return touch({x, y}); }

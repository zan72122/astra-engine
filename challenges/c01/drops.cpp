// Distance is measured along the leaf's midrib. The renderer magnifies 1 unit to 9 px.
#include "../../src/nagifx.hpp"

using namespace nq;
namespace {
constexpr int neckTicks = 30;
constexpr float pinning = 500;
// A half-resolution strip in leaf-local coordinates. Only the contact patch
// is wetted. The deadline is stored in simulation ticks, independent of RAF.
constexpr int width=400, height=60, drying=360;
constexpr float zoom=9;
int until[width*height];
void stamp(const Drop& d, int now) {
    const float cx = width*.5f - d.pos.x*zoom*.5f;
    const float radius = d.radius*zoom*.31f;
    for (int y=0; y<height; ++y) {
        const float span = sq(radius)-sq(y+.5f-height*.5f);
        if (span <= 0) continue;
        const float dx = sqrtf(span);
        const int l = max(0,int(ceilf(cx-.5f-dx)));
        const int r = min(width-1,int(floorf(cx-.5f+dx)));
        for (int x=l; x<=r; ++x) until[y*width+x] = now+drying;
    }
}
struct Scene {
    Drop a{{-26,0},{},5}, b{{-6,0},{},5};
    int now = 0, contact = -1, joined = -1;
    bool bridge = true;

    void tick() {
        ++now;
        if (joined >= 0) {
            // A shallow lip at the tip arrests the drop.
            if (a.pos.x < 30) {
                a.roll({a.pos.x < -4 ? 85.f : 92.f, 0}, pinning, DT);
                if (a.pos.x >= 30) {
                    a.pos.x = 30;
                    a.vel = {};
                }
            }
            return;
        }
        if (contact < 0) {
            // The higher patch steepens. The lower drop stays pinned.
            a.roll({now <= 84 ? 85.f : 145.f, 0}, pinning, DT);
            b.roll({85, 0}, pinning, DT);
            if ((b.pos - a.pos).mag() > a.radius + b.radius) return;
            contact = now;
        }
        // Hold the two masses and their incoming momenta while the neck grows.
        if ((!bridge || now-contact >= neckTicks) && a.merge(b)) joined = now;
    }

    void soak() const {
        stamp(a, now);
        if (b.radius>0) stamp(b, now);
    }

    float progress() const {
        if (joined >= 0) return 1;
        return contact < 0 ? 0 : float(now-contact)/neckTicks;
    }
};
Scene scene;
}

#define API extern "C" __attribute__((used))
API void reset(int bridge) {
    scene = Scene{};
    scene.bridge = bridge;
    std::fill_n(until, width*height, 0);
    scene.soak();
}
API void advance(int ticks) {
    for (int i=0; i<ticks; ++i) {
        scene.tick();
        scene.soak();
    }
}
API uint8_t* wetMap() {
    static uint8_t mask[width*height];
    for (int i=0; i<width*height; ++i) {
        float f = sat(float(until[i]-scene.now)/drying);
        mask[i] = uint8_t(255*f*f*(3-2*f)+.5f);
    }
    return mask;
}
API int mapWidth() { return width; }
API int mapHeight() { return height; }
API float magnification() { return zoom; }
API int ticks() { return scene.now; }
API int contact() { return scene.contact; }
API int joined() { return scene.joined; }
API float progress() { return scene.progress(); }
API float distanceA() { return scene.a.pos.x; }
API float distanceB() { return scene.b.pos.x; }
API float radiusA() { return scene.a.radius; }
API float radiusB() { return scene.b.radius; }

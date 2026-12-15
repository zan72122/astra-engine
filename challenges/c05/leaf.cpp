#include "nagifx.hpp"

namespace {
using namespace nq;
constexpr int count = 32, rows = 23, vertices = 3*rows;
constexpr float floorY = 636, rad = PI/180;
enum Model { Center, Outline, Continuous, Slow, Wide, Drag, Gust, Calm };
struct Pose {
    V p, v;
    float tilt, roll, hit;
};
struct Leaf {
    Pose now, prev;
    float radius, phase, tempo, direction, hue;
    float impactTilt, impactRoll;
};
struct Point {
    float x,y,z; // rest mesh, units of half-length
    float u,v;
};
struct Vertex {
    V p;
    float u,v, hue, light;
};
static_assert(sizeof(Pose)==7*sizeof(float) && sizeof(Vertex)==6*sizeof(float));
Leaf leaves[count];
Point mesh[vertices];
Vertex stream[count][vertices];
Pose states[count];
int model, tick, contacts, penetrations;
float maxAngle;

void shape() {
    for (int i=0;i<rows;++i) {
        // A tapered petiole, then a shallow V with a bowed midrib and toothed margins.
        float u = i < 2 ? -.13f+.065f*i : float(i-2)/(rows-3);
        float w = i < 2 ? .019f : .485f*powf(max(0.f,sinf(PI*u)),.74f)
                  * (1.2f-.42f*u) * (i%2 ? .93f : 1.f) + .018f*(1-u);
        for (int j=-1;j<=1;++j) {
            float v = j*w;
            mesh[3*i+j+1] = {2*u-1, v, .13f*sinf(PI*u)+.32f*fabsf(v), u,v};
        }
    }
}

// Orthographic projection. Both contacts and the WebGL batch use these points.
struct Basis {
    V axis, side, arch;
    Basis(const Pose &s, float radius) {
        axis = dir(s.tilt)*radius;
        side = axis.perp()*cosf(s.roll);
        arch = axis.perp()*sinf(s.roll);
    }
    V offset(const Point &p) const {return axis*p.x + side*p.y + arch*p.z;}
};
float support(const Pose &s, float radius) {
    const Basis b(s,radius);
    float low=0;
    for (const Point &p:mesh) low=max(low,b.offset(p).y);
    return low;
}

void fly(Leaf &leaf) {
    Pose &s=leaf.now;
    const int sample=model<Continuous ? tick/12*12 : tick;
    const float period=(model<Slow ? 1.32f : 2.08f)*leaf.tempo;
    const float phase=leaf.phase+TAU*sample*DT/period;
    // All variants launch at exactly the same pose, including the wider oscillation.
    const float t=sat(sample/72.f);
    const float amplitude=model<Wide ? 98 : 98+34*t*t*(3-2*t);
    s.tilt=rad*34*cosf(phase);
    s.roll=leaf.direction*rad*amplitude*sinf(phase);
    // Tilted blades glide sideways; wind is a target air velocity in px/s.
    const float glide=-116*sinf(2*s.tilt);
    float wind=model==Calm ? 0 : 32;
    if (model==Gust) {
        // Two coherent waves. A stationary point sees the same 12 s mean as Drag.
        const float time=tick*DT;
        wind+=57*sinf(TAU*(time/4-s.p.x/2100)+.32f)
             +13*sinf(TAU*(time/1.5f+s.p.y/1300));
    }
    s.v.x=mix(s.v.x,wind+glide,1-expf(-3.6f*DT));
    // Squared vertical component of the blade normal controls projected drag.
    const float ny=cosf(s.tilt)*sinf(s.roll);
    const float drag=model<Drag ? 3.2f : 1.45f+3.2f*ny*ny;
    s.v.y=(s.v.y+350*DT)*expf(-drag*DT);
    s.p=s.p+s.v*DT;
}

void step(Leaf &leaf) {
    Pose &s=leaf.now;
    leaf.prev=s;
    if (!s.hit) {
        fly(leaf);
    } else {
        // Keep contact while the blade rolls onto the nearer face and slides to rest.
        float t=sat((tick-s.hit)/54.f);
        float ease=t*t*(3-2*t);
        float end=roundf(leaf.impactRoll/PI)*PI;
        end+=copysignf(1.12f,leaf.impactRoll-end);
        s.tilt=leaf.impactTilt*(1-ease);
        s.roll=mix(leaf.impactRoll,end,ease);
        s.v.x*=expf(-11*DT);
        s.p.x+=s.v.x*DT;
    }
    float extent=support(s,leaf.radius);
    float stop=floorY-(model==Center ? 0 : extent);
    if (s.hit || s.p.y>=stop) {
        s.p.y=stop;
        s.v.y=0;
        if (!s.hit) {
            s.hit=tick;
            leaf.impactTilt=s.tilt;
            leaf.impactRoll=s.roll;
            ++contacts;
            if (s.p.y+extent>floorY+.001f) ++penetrations;
        }
    }
    maxAngle=max(maxAngle,max(fabsf(s.roll-leaf.prev.roll),fabsf(s.tilt-leaf.prev.tilt))/rad);
}
}

#define API extern "C" __attribute__((used,visibility("default")))
API void reset(uint32_t seed, int mode) {
    Random r{seed};
    tick=contacts=penetrations=0;
    maxAngle=0;
    model=mode;
    shape();
    for (int i=0;i<count;++i) {
        Leaf &leaf=leaves[i];
        leaf={};
        leaf.radius=r.range(14,23)+21.f*i/(count-1);
        leaf.phase=r.range(0,TAU);
        leaf.tempo=r.range(.88f,1.16f);
        leaf.direction=r.next()<.5f ? 1 : -1;
        leaf.hue=r.next();
        Pose &s=leaf.now;
        s.p={r.range(76,953),r.range(-286,380)};
        s.v={r.range(-29,29),r.range(5,36)};
        s.tilt=rad*34*cosf(leaf.phase);
        s.roll=leaf.direction*rad*98*sinf(leaf.phase);
        leaf.prev=s;
    }
}
API void advance(int n) {
    for (int j=0;j<n;++j) {
        ++tick;
        for (auto &leaf:leaves) step(leaf);
    }
}
API const Pose *poses() {
    for (int i=0;i<count;++i) states[i]=leaves[i].now;
    return states;
}
API const Vertex *frame(float alpha) {
    for (int i=0;i<count;++i) {
        const Leaf &leaf=leaves[i];
        const Pose &a=leaf.prev, &b=leaf.now;
        const Basis from(a,leaf.radius), to(b,leaf.radius);
        float roll=mix(a.roll,b.roll,alpha);
        for (int j=0;j<vertices;++j) {
            const Point &p=mesh[j];
            // Interpolate projected vertices: the half-plane y <= floorY is convex.
            V pos=mix(a.p+from.offset(p), b.p+to.offset(p),alpha);
            float light=cosf(roll)+p.v*.46f*sinf(roll);
            stream[i][j]={pos,p.u,p.v,leaf.hue,light};
        }
    }
    return stream[0];
}
API int size() {return count;}
API int sections() {return rows;}
API int ticks() {return tick;}
API int landed() {return contacts;}
API int failed() {return penetrations;}
API float worst() {return maxAngle;}

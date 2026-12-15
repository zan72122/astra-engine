#include "nagifx.hpp"

namespace {
using namespace nq;
constexpr V source{805,34}, target{478,663};
constexpr int trunkSteps = 128, roots = 10;
constexpr int steps[] = {trunkSteps,32,16,8};

// The same record is read by the renderer and by the geometry checks.
// Identifiers are floats so that a typed array can view the whole stream.
struct Segment {
    V a,b;
    float level, taper, line, parent;
};
static_assert(sizeof(Segment) == 8*sizeof(float));
// Per primary: at most three secondary lines, with two twigs each.
constexpr int maxSegments = trunkSteps + roots*(32 + 3*16 + 6*8);
// WebGL uploads whole rows of 256 records, even for the last partial row.
Segment stream[((maxSegments+255)/256)*256];
int count, lines;

uint32_t derive(uint32_t seed, uint32_t id) {
    uint32_t x = seed + id*0x9e3779b9u;
    x = (x ^ (x >> 16))*0x7feb352du;
    x = (x ^ (x >> 15))*0x846ca68bu;
    return (x ^ (x >> 16)) | 1u;
}

// Split along the local normal, keeping both endpoints unchanged.
// Small scales decay slightly slower than the chord length.
void subdivide(V *p, int n, float amplitude, Random &rng) {
    if (n == 1) return;
    const int m = n/2;
    const V normal = (p[n]-p[0]).perp().unit();
    p[m] = mix(p[0],p[n],.5f) + normal*rng.range(-amplitude,amplitude);
    subdivide(p,m,amplitude*.56f,rng);
    subdivide(p+m,m,amplitude*.56f,rng);
}

enum Method { Chord, Attached, Recursive, Probabilistic };
enum Motion { Still, Jump, Smooth };
enum Growth { Full, Simultaneous, Relay };
constexpr int duration[] = {48,16,8,4};
constexpr int period = 144, interval = 9;

// Use the same two noise samples in both animated modes. The reference
// polyline decides topology even when the visible channel moves.
struct Frame {
    int method, motion, growth, phase;
    uint32_t key;
    float blend;
};
Frame frame;

void jitter(const V *ref, V *live, int n, float amplitude, Random &a, Random &b) {
    if (n == 1) return;
    const int m = n/2;
    const V offset = ((live[0]-ref[0])+(live[n]-ref[n]))*.5f;
    const V normal = (ref[n]-ref[0]).perp().unit();
    float noise = mix(a.range(-1,1),b.range(-1,1),frame.blend);
    live[m] = ref[m]+offset+normal*(min(6.f,amplitude*.48f)*noise);
    jitter(ref,live,m,amplitude*.56f,a,b);
    jitter(ref+m,live+m,m,amplitude*.56f,a,b);
}

void line(V start, V end, V origin, uint32_t key, int level, int parent, float birth) {
    const int method = frame.method;
    const float progress = frame.growth == Full ? 1.f : sat((frame.phase-birth)/duration[level]);
    if (progress == 0) return;
    const int id = lines++, n = steps[level];
    V p[trunkSteps+1];
    p[0] = start;
    p[n] = end;
    Random shape{derive(key,1)};
    const float amplitude = (end-start).mag()*.17f;
    subdivide(p,n,amplitude,shape);
    V moving[trunkSteps+1];
    const V *live = p;
    if (frame.motion != Still) {
        moving[0] = origin;
        moving[n] = end;
        Random a{derive(key,100+frame.key)}, b{derive(key,100+frame.key+1)};
        jitter(p,moving,n,amplitude,a,b);
        live = moving;
    }

    // Cut only the last visible segment. The same parameter also determines
    // the first instant at which each child is allowed to grow.
    const float head = progress*n;
    for (int i=0;i<head;++i) {
        const V tip = i+1 <= head ? live[i+1] : mix(live[i],live[i+1],head-i);
        stream[count++] = {live[i],tip,float(level),float(i)/n,float(id),float(parent)};
    }
    auto arrival = [&](int at) {
        return frame.growth == Relay ? birth + float(at*duration[level])/n : 0.f;
    };
    if (level) {
        if (method < Recursive || level == 3) return;
        // Randomness belongs to a path, not its order in the traversal.
        // Skipping one subtree never moves another one.
        const int candidates = level == 1 ? 3 : 2;
        for (int j=0;j<candidates;++j) {
            const uint32_t child = derive(key,10+j);
            Random rng{child};
            const float chance = rng.next();
            if (method == Probabilistic && chance >= (level == 1 ? .8f : .56f))
                continue;
            const int at = int((j+rng.range(.45f,1.05f))*n/(candidates+.60f));
            const V axis = end-start;
            const float sign = rng.next() < .5f ? -1.f : 1.f;
            const float angle = rng.range(.37f,1.23f) * sign;
            const float scale = rng.range(.24f,.58f);
            const V delta = (axis*cosf(angle) + axis.perp()*sinf(angle))*scale;
            const V tip{clamp(p[at].x+delta.x,32.f,1248.f),
                        clamp(p[at].y+delta.y,30.f,640.f)};
            if ((tip-p[at]).mag() >= 12.f)
                line(p[at],tip,live[at],child,level+1,id,arrival(at));
        }
        return;
    }
    for (int j=0;j<roots;++j) {
        const uint32_t child = derive(key,10+j);
        Random rng{child};
        const int at = 12 + 11*j + int(rng.range(0,6));
        const float side = j%2 ? 1.f : -1.f;
        const V delta{side*rng.range(125,330), rng.range(28,210)};
        const V tip{clamp(p[at].x+delta.x,56.f,1224.f), min(p[at].y+delta.y,641.f)};
        V base = method == Chord ? mix(start,end,float(at)/n) : p[at];
        line(base,tip,method == Chord ? base : live[at],child,1,id,arrival(at));
    }
}
}

#define API extern "C" __attribute__((used,visibility("default")))
API int generate(uint32_t seed, int method, int tick, int motion, int growth) {
    const int phase = tick % period;
    const float t = float(tick % interval)/interval;
    frame = {method,motion,growth,phase,uint32_t(tick/interval),
             motion == Smooth ? t*t*(3-2*t) : 0.f};
    count = lines = 0;
    line(source,target,source,seed,0,-1,0);
    return count;
}
API const Segment *data() { return stream; }

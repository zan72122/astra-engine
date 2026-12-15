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
Segment stream[trunkSteps + roots*(32 + 3*16 + 6*8)];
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

void line(V start, V end, uint32_t key, int method, int level, int parent) {
    const int id = lines++, n = steps[level];
    V p[trunkSteps+1];
    p[0] = start;
    p[n] = end;
    Random shape{derive(key,1)};
    subdivide(p,n,(end-start).mag()*.17f,shape);
    for (int i=0;i<n;++i)
        stream[count++] = {p[i],p[i+1],float(level),float(i)/n,float(id),float(parent)};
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
                line(p[at],tip,child,method,level+1,id);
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
        line(base,tip,child,method,1,id);
    }
}
}

#define API extern "C" __attribute__((used,visibility("default")))
API int generate(uint32_t seed, int method) {
    count = lines = 0;
    line(source,target,seed,method,0,-1);
    return count;
}
API const Segment *data() { return stream; }

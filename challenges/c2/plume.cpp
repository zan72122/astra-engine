// One translation unit gives this local renderer access to NagiFX's Scene.
// The shared simulator, C ABI, probes and A1 render() stay intact.
#include "../../src/core.cpp"

namespace {
float reach(const Emitter &e) {
    // Distance at midpoint speed and lifetime under exponential drag.
    float v = (e.startSpeed[0] + e.startSpeed[1]) * .5f;
    float t = (e.startLifetime[0] + e.startLifetime[1]) * .5f;
    return v * (e.drag < .0001f ? t : (1 - expf(-e.drag*t))/e.drag);
}

void plume(Scene &w, float now) {
    const auto &e = w.e;
    V axis = w.jet(now), side = axis.perp();
    float length = min(815.f, reach(e)) * (1 + .18f*w.press);
    float gain = sat(e.rateOverTime*w.gain / 700.f);
    if (length < 1 || gain <= 0) return;
    float power = sat(length/725);
    float width = 18 + 12*power + 4*w.press;
    Color base = e.colorOverLifetime.at(0);
    Color fire = e.colorOverLifetime.at(.37f);
    // A soft halo and three short compression zones give the jet a hot throat.
    auto glow = [&](float x, float rx, float ry, Color c, float a) {
        w.draw(w.handle+axis*x, axis*rx, ry, HAZE, c, a*gain);
    };
    glow(.29f*length, .64f*length, 3.8f*width, fire, .48f);
    glow(0, 115, 145, rgb(0x174aff), .44f);
    glow(.045f*length, .17f*length, width*1.6f, rgb(0x087aff), .89f);
    for (int j=0; j<3; ++j) {
        float u = .065f + .108f*j;
        glow(u*length, .054f*length, width*(.58f-.06f*j), base, .70f-.1f*j);
    }
    // Connected sections share normals through Scene::line. Broad layers carry
    // colour, narrow strands shear away as the stream cools.
    for (int j=0; j<24; ++j) {
        bool fine = j>=12;
        float phase = j*2.39996f;
        float extent = .72f+.21f*cosf(phase)+.065f*sinf(now*5+phase);
        float drift = sinf(phase)*width*(fine ? 2.3f : .94f);
        V prev{};
        for (int i=0; i<=60; ++i) {
            float s = i/60.f, u = s*extent;
            float roll = 18*u - now*8 + phase;
            float eddy = sinf(roll) + .44f*sinf(2.3f*roll + now*3) +
                         .23f*sinf(4.2f*roll + phase);
            float y = drift*(.14f+u) + width*w.twist*(.08f + u*u)*eddy;
            y += width*u*.45f*sinf(u*9 - now*4);
            V p = w.handle + axis*(length*u) + side*y;
            if (i) {
                float fade = (1-s)*(.74f+.24f*sq(sinf(roll)));
                float r = (fine ? 1.6f : width*(.44f+.35f*sq(cosf(phase))))*(1-.85f*s);
                Color col = e.colorOverLifetime.at(.18f+.77f*s);
                w.line(prev,p,r,col,gain*fade*(fine ? 1.2f : .26f));
            }
            prev = p;
        }
    }
    w.draw(w.handle,side*124,1.9f,STREAK,rgb(0x87dfff),gain*.94f);
}

void sparks(Scene &w, float now, float alpha, bool compensate) {
    // Scene::tick multiplies emission by this factor on press. Compensate
    // only near birth so the additional sparks stay visible in the tail.
    float factor = 1 + w.press*.64f + w.impulse*2;
    float exposure = compensate ? 1/factor : 1;
    for (int i=0; i<w.count; ++i) {
        const Particle &p = w.particles[i];
        float u = p.age/p.life;
        float r = p.size*w.e.sizeOverLifetime.at(u);
        Color c = w.e.colorOverLifetime.at(u);
        c.a *= mix(exposure,1.f,sat(3*u));
        V x = mix(p.prev,p.pos,alpha);
        if (p.sprite==STREAK) {
            float span = p.vel.mag()*(.003f+.014f*p.noise)+r;
            w.draw(x,p.vel.unit()*span,r*.42f,STREAK,c,.85f*sat(.10f+u*4));
        } else if (p.sprite==HAZE) {
            w.point(x,r,HAZE,c,.066f*sat(.32f+u*4));
        } else {
            float pulse = .72f+.28f*sinf(now*10+32*p.noise);
            w.point(x,r,DOT,c,1.42f*pulse);
            w.point(x,r*4,HAZE,c,.35f*pulse);
        }
    }
}
} // namespace

// raw=1 replays the uncompensated second pass for the comparison.
API int c2Render(float alpha, int raw) {
    auto &w = world;
    if (w.style!=1) return render(alpha);
    float now = w.t - (1-alpha)*DT;
    w.ns = 0;
    w.sky(now);
    plume(w,now);
    sparks(w,now,alpha,!raw);
    return w.ns;
}
API float nozzleX() {return world.handle.x;}
API float nozzleY() {return world.handle.y;}
API float heading(float alpha) {
    V a = world.jet(world.t - (1-alpha)*DT);
    return atan2f(-a.y,-a.x);
}

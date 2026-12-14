// c++ -std=c++17 -O2 -I../../src check.cpp -o work/check && work/check
#include "flow.hpp"
#include <cassert>
#include <cstdio>

using namespace nq;

static void checkGrid(const Flow &g) {
    for (int i=0; i<g.N; ++i) {
        float speed=g.u[i].mag();
        assert(std::isfinite(speed) && speed<=820.001f);
        if (i%g.W==0 || i%g.W==g.W-1 || i<g.W || i>=g.N-g.W) assert(speed==0);
    }
}

static void baseline() {
    Flow test;
    Grid reference;
    for (int t=0; t<1800; ++t) {
        V pos{640+380*cosf(t*.017f),360+160*sinf(t*.011f)}, v=dir(t*.012f)*2400;
        test.inject(pos,v,110,.8f);
        reference.inject(pos,v,110,.8f);
        test.tick();
        reference.tick();
        checkGrid(test);
        for (int i=0; i<test.N; ++i) {
            assert(test.u[i].x==reference.u[i].x && test.u[i].y==reference.u[i].y);
        }
    }
}

static void projection() {
    // A pure pressure gradient, including cells adjacent to the walls.
    // Projecting it should remove velocity, without injecting any curl away from the rim.
    for (float r : {1.f,1.4f}) {
        Flow g;
        g.relaxation=r;
        g.sweeps=16;
        g.tick();
        for (V v:g.u) assert(v.mag()==0);
        Random rng{72122};

        float energy=0;
        for (int y=1; y<g.H-1; ++y) for (int x=1; x<g.W-1; ++x) {
            int i=y*g.W+x;
            g.p[i]=rng.range(-100,100);
        }
        for (int y=1; y<g.H-1; ++y) for (int x=1; x<g.W-1; ++x) {
            int i=y*g.W+x;
            V v{g.p[i+1]-g.p[i-1],g.p[i+g.W]-g.p[i-g.W]};
            g.tmp[i]=v;
            energy+=v.dot(v);
        }
        g.project();
        checkGrid(g);
        float left=0;
        for (V v:g.u) left+=v.dot(v);
        assert(left<.002f*energy);
        for (int y=2; y<g.H-2; ++y) for (int x=2; x<g.W-2; ++x) {
            int i=y*g.W+x;
            float spin=g.u[i+1].y-g.u[i-1].y-g.u[i+g.W].x+g.u[i-g.W].x;
            assert(fabsf(spin)<.001f);
        }
    }
}

static void confinement() {
    for (float sign : {-1.f,1.f}) {
        Flow g;
        g.confinement=1.5f;
        g.relaxation=1.4f;
        g.sweeps=4;
        g.tick();
        for (V v:g.u) assert(v.mag()==0);
        // Gaussian vortex, in both directions. At the right the impulse is tangential.
        for (int y=1; y<g.H-1; ++y) for (int x=1; x<g.W-1; ++x) {
            V radius{float(x-48),float(y-27)};
            g.tmp[y*g.W+x]=radius.perp()*(sign*50*expf(-radius.dot(radius)/32));
        }
        int right=27*g.W+50;
        V old=g.tmp[right];
        g.confine();
        assert(sign*(g.tmp[right].y-old.y)>0 && fabsf(g.tmp[right].x)<1.e-4f);
        g.project();
        checkGrid(g);
    }
}

int main() {
    baseline();
    projection();
    confinement();
    puts("D1 parity, wall, speed, rest, gradient, curl and confinement checks passed");
}

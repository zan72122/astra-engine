#pragma once
#include "nagifx.hpp"

// Keep D1's storage, sampler, inject(), wall velocities and units. Do not change
// the shared scene, the particle integrator or the guide curve for this test.
struct Flow : nq::Grid {
    int sweeps = 8;

    void tick() {
        using namespace nq;
        for (int y=1; y<H-1; ++y) for (int x=1; x<W-1; ++x) {
            int i=y*W+x;
            V a{x/scale, y/scale};
            tmp[i]=sample(a-u[i]*(2*DT))*.989f;
        }
        for (int y=1; y<H-1; ++y) for (int x=1; x<W-1; ++x) {
            int i=y*W+x;
            div[i]=-.5f*(tmp[i+1].x-tmp[i-1].x+tmp[i+W].y-tmp[i-W].y);
            p[i]=0;
        }
        float *a=p, *b=p2;
        for (int k=0; k<sweeps; ++k) {
            for (int y=1; y<H-1; ++y) for (int x=1; x<W-1; ++x) {
                int i=y*W+x;
                b[i]=.25f*(div[i]+a[i+1]+a[i-1]+a[i+W]+a[i-W]);
            }
            std::swap(a,b);
        }
        for (int y=1; y<H-1; ++y) for (int x=1; x<W-1; ++x) {
            int i=y*W+x;
            u[i]=(tmp[i]-V{a[i+1]-a[i-1],a[i+W]-a[i-W]}*.5f).cap(820);
        }
    }
};

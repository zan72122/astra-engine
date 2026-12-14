#pragma once
#include "nagifx.hpp"

// Keep D1's storage, sampler, inject(), wall velocities and units. Do not change
// the shared scene, the particle integrator or the guide curve for this test.
struct Flow : nq::Grid {
    int sweeps = 8;
    float relaxation = 0;  // 0 = A1 Jacobi, otherwise pressure SOR

    float confinement = 0;  // per second

    void confine() {
        using namespace nq;
        // Reuse the pressure RHS until projection. Store h * curl (px/s).
        // The outside ring is zero. Read all curls before changing velocities.
        for (int y=1; y<H-1; ++y) for (int x=1; x<W-1; ++x) {
            int i=y*W+x;
            div[i]=.5f*(tmp[i+1].y-tmp[i-1].y-tmp[i+W].x+tmp[i-W].x);
        }
        for (int y=1; y<H-1; ++y) for (int x=1; x<W-1; ++x) {
            int i=y*W+x;
            V grad{fabsf(div[i+1])-fabsf(div[i-1]),fabsf(div[i+W])-fabsf(div[i-W])};
            V n=grad.unit();
            tmp[i]=tmp[i]+V{n.y,-n.x}*(div[i]*confinement*(2*DT));
        }
    }

    // One pressure increment projects onto the cell's divergence constraint.
    // Apply its gradient immediately (Gauss-Seidel), excluding fixed wall DOFs.
    // No pressure history. The residual is read from the current velocities.
    void project() {
        for (int k=0; k<sweeps; ++k) {
            for (int y=1; y<H-1; ++y) for (int x=1; x<W-1; ++x) {
                int i=y*W+x;
                float r=tmp[i+1].x-tmp[i-1].x+tmp[i+W].y-tmp[i-W].y;
                int n=4-(x==1 || x==W-2)-(y==1 || y==H-2);
                float correction=relaxation*r/n;
                if (x<W-2) tmp[i+1].x-=correction;
                if (x>1)   tmp[i-1].x+=correction;
                if (y<H-2) tmp[i+W].y-=correction;
                if (y>1)   tmp[i-W].y+=correction;
            }
        }
        for (int i=0; i<N; ++i) u[i]=tmp[i].cap(820);
    }

    void tick() {
        using namespace nq;
        for (int y=1; y<H-1; ++y) for (int x=1; x<W-1; ++x) {
            int i=y*W+x;
            V a{x/scale, y/scale};
            tmp[i]=sample(a-u[i]*(2*DT))*.989f;
        }
        if (confinement>0) confine();
        if (relaxation>0) return project();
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

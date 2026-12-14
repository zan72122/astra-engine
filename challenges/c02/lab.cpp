#include "flow.hpp"
#include "scene.inc"  // src/core.cpp with just Scene::grid's type changed by build.sh

API void configure(int sweeps, float relaxation, float confinement) {
    world.grid.sweeps=sweeps;
    world.grid.relaxation=relaxation;
    world.grid.confinement=confinement;
}
API float *velocity() { return &world.grid.u[0].x; }

// Same no-pointer update as Scene::tick with the particle and render work omitted.
// 0 = water.json, 1 = tests/physics.cpp, 2 = turn the wave off at 3 s.
API void gridSteps(int input, int first, int n) {
    auto &g=world.grid;
    const float strength=g.confinement;
    for (int t=first; t<first+n; ++t) {
        if (input==1) {
            g.inject({640+380*cosf(t*.017f),360+160*sinf(t*.011f)},dir(t*.012f)*2400,110,.8f);
            g.tick();
        } else if (input==2 && t>=180) {
            g.tick();
        } else {
            if (input==2) g.confinement=0;  // identical release field across strengths
            world.t=(2*t+2)*DT;
            world.fluidStep();
            g.confinement=strength;
        }
    }
}

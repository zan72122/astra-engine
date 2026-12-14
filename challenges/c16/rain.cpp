// Reuse A1's Scene pool, seeded RNG, fixed clock, emitter accumulator and
// 12-float Sprite stream. Only the rain motion and material selection are local.
#include "core.cpp"

namespace {
int rejected, requested;
constexpr float splashTime=.16f;
void stepRain(){
    auto &w=world;
    ++w.step;
    for(int i=0;i<w.count;){
        auto &p=w.particles[i];
        p.prev=p.pos;
        p.age+=DT;
        if(p.age>=p.life+splashTime){
            p=w.particles[--w.count];
            continue;
        }
        // Stop exactly at the deck even when contact falls between two ticks.
        p.pos=p.pos+p.vel*clamp(p.life-(p.age-DT),0.f,DT);
        ++i;
    }
    const int births=w.e.take(1);
    requested+=births;
    for(int i=0;i<births;i++){
        if(w.count==LIMIT){rejected+=births-i;break;}
        const float d=w.rnd.next(),speed=345+560*d;
        V start={w.rnd.range(0,1060),-12};
        const float hit=364+174*d*d;
        auto &p=w.particles[w.count++];
        p={start,start,{-speed*w.rnd.range(.135f,.18f),speed},
           0,(hit-start.y)/speed,.52f+.79f*d,d,STREAK};
    }
}
}
API void rainReset(int rate){
    reset(0,72122);
    world.e.rateOverTime=clamp(rate,0,24000);
    rejected=requested=0;
}
API void rainAdvance(int n){for(int i=0;i<n;i++)stepRain();}
API int rainRejected(){return rejected;}
API int rainRequested(){return requested;}
API int rainFrame(float alpha){
    auto &w=world;
    w.ns=0;
    for(int i=0;i<w.count;i++){
        const auto &p=w.particles[i];
        const int slot=w.ns;
        const float d=p.noise;
        const V center=mix(p.prev,p.pos,alpha);
        const float age=p.age-(1-alpha)*DT;
        Color tint={.74f,.87f,1.f,.14f+.53f*d*d};
        if(age<p.life){
            const V half=p.vel*(.005f+.011f*d);
            w.draw(center-half,half,p.size,STREAK,tint,1);
        }else{
            const float t=sat((age-p.life)/splashTime), r=(1+9*d)*sqrtf(t);
            w.draw(p.pos,{r,0},.55f+.21f*r,BUBBLE,tint,(1-t)*.8f);
        }
        // Spare component (not needed for the two rain materials).
        if(w.ns>slot) w.sprites[slot].endNormal.x=d;
    }
    return w.ns;
}

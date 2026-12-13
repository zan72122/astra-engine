// NagiFX C1. A falling parcel has a ground coordinate and a height.
// The floor stores a water column per cell. Volume units are relative.
#include "../../src/nagifx.hpp"
using namespace nq;

namespace {
constexpr int W=208, H=156, N=W*H, LIMIT=2048;
constexpr float PX=1280.f/W, PY=PX*.5625f, TOP=120, UP=.8267973f;
constexpr float MASS=4.f, RIM=97, LENGTH=186;
float ease(float a,float b,float t){
    t=sat((t-a)/(b-a)); return t*t*(3-2*t);
}

// A cylinder tipped towards screen right and towards the camera.
// The renderer uses the very same centre, axis and bottom point of the lip.
struct Pose {
    V centre,axis,mouth,lip;
    float depth,theta,lift,rate;
};
Pose bucket(float t){
    float lift=ease(.05f,.94f,t)-ease(2.27f,3.4f,t);
    float theta=1.65f*ease(.22f,1.41f,t)+.31f*ease(1.4f,2.4f,t)
               -.53f*ease(2.48f,3.4f,t);
    float c=cosf(theta),s=sinf(theta);
    V axis={.8f*s,.3375f*s-UP*c};
    V down={.8f*c,.3375f*c+UP*s};
    V centre={274+35*lift-20*ease(2.5f,3.5f,t),321+12*lift};
    float height=mix(93.f,242.f,lift);
    V mouth=centre+axis*(LENGTH*.5f);
    V lip=mouth+down*RIM;
    return {centre-V{0,UP*height},axis,mouth-V{0,UP*height},lip-V{0,UP*height},
            .6f*UP*s+.5625f*c,theta,height,
            ease(.59f,1.13f,t)*(1-ease(1.65f,2.65f,t))};
}

struct Parcel {
    V ground,vel;
    float z,vz,r,mass;
    float launch;
    bool secondary() const {return mass<MASS;}
};
static_assert(sizeof(Parcel)==9*sizeof(float));
static_assert(sizeof(Pose)==12*sizeof(float));

struct Cell {
    float h,soil,bed,absorb;
    float east,south,limit;
};
struct Report {
    double in,air,water,soil;
    int wet,mark,bad,edge;
    float maxH;
};
struct Spill {
    Emitter source;
    Random rng;
    Parcel drops[LIMIT];
    Cell floor[N];
    struct Ring {V centre;float time;};
    Ring ripples[6];
    Pose pose;
    int step,live,born,landed;
    bool mobile,active;

    void init(uint32_t seed,bool flow){
        rng.s=seed; mobile=flow;active=false;
        step=live=born=landed=0;
        for(auto &r:ripples)r={{},-10};
        source=Emitter{};
        source.rateOverTime=1360;
        pose=bucket(0);
        for(int i=0;i<N;i++){
            float x=i%W, y=i/W;
            float ridges=sinf(.098f*x+.064f*y)*cosf(.15f*y-.03f*x)
                       +.42f*sinf(.32f*x+.21f*y+2*cosf(.34f*y));
            float grain=rng.next();
            floor[i]={0,0, .095f*ridges+.035f*grain-.0015f*x,
                      .104f+.025f*ridges+.025f*grain,0,0,0};
        }
    }

    void emit(Pose last){
        int n=min(LIMIT-live,source.take(pose.rate));
        for(int j=0;j<n;j++){
            V p=Emitter::birth(last.lip,pose.lip,j,n);
            float z=pose.lift+LENGTH*.5f*cosf(pose.theta)-RIM*sinf(pose.theta);
            float side=rng.range(-1,1)*pose.rate;
            p=p+V{-.6f,.45f}*(side*47);
            float jet=250+pose.rate*605+rng.range(-60,60);
            V velocity={jet,jet*.089f+rng.range(-52,52)};
            drops[live++]={p+V{0,z*UP},velocity,z,rng.range(-110,28),
                           rng.range(3,8),MASS,float(step)};
            ++born;
        }
    }

    void land(V pos,float amount){
        active=true;
        int x=clamp(int(pos.x/PX),2,W-3), y=clamp(int((pos.y-TOP)/PY),2,H-3);
        // Compact, normalised footprint. No source term after impact.
        for(int b=-1;b<=1;++b)for(int a=-1;a<=1;++a)
            floor[(y+b)*W+x+a].h+=amount*(a?1:2)*(b?1:2)/16;
    }

    void flight(){
        for(int i=0;i<live;){
            auto &d=drops[i];
            d.ground=d.ground+d.vel*DT;
            d.vz-=1980*DT; d.z+=d.vz*DT;
            if(d.z>0){++i;continue;}
            if(!d.secondary()){
                // Wave packets start at actual primary impacts.
                if(landed%320==0)ripples[landed/320%6]={d.ground,step*DT};
                ++landed;
            }
            if(!d.secondary()&&rng.next()<.2f){
                land(d.ground,d.mass*.875f);
                d.mass*=.125f;
                d.launch=float(step);
                V kick=dir(rng.next()*TAU)*rng.range(80,425);
                d.vel={kick.x+92,kick.y*.5625f};
                d.vz=rng.range(140,510); d.z=0; d.r=rng.range(1.4f,4.5f);
                ++i;
            }else{
                land(d.ground,d.mass);
                d=drops[--live];
            }
        }
    }

    // Damped flux along each shared edge. A single donor budget limits
    // all outgoing edges together, even when the free surface is steep.
    static float flux(const Cell& a,const Cell& b,float old){
        if(a.h+b.h<=0)return 0;
        float drive=a.h-b.h+a.bed-b.bed;
        float q=old*.895f+.233f*drive*min(1.f,8*(a.h+b.h));
        return clamp(q,-b.h,a.h);
    }
    void move(){
        for(int y=1;y<H-1;y++)for(int x=1;x<W-1;x++){
            int i=y*W+x;
            auto &a=floor[i];
            if(x<W-2)a.east=flux(a,floor[i+1],a.east);
            if(y<H-2)a.south=flux(a,floor[i+W],a.south);
            if(a.h<=0)continue; // a dry cell cannot donate
            float out=max(0.f,a.east)+max(0.f,a.south)
                     -min(0.f,floor[i-1].east)-min(0.f,floor[i-W].south);
            a.limit=out>a.h*.94f ? a.h*.94f/out : 1;
        }
        for(int y=1;y<H-1;y++)for(int x=1;x<W-1;x++){
            int i=y*W+x;
            auto &a=floor[i];
            auto pass=[](Cell& left,Cell& right,float& q){
                if(q==0)return;
                q*=q>0?left.limit:right.limit;
                left.h-=q;right.h+=q;
            };
            pass(a,floor[i+1],a.east);
            pass(a,floor[i+W],a.south);
        }
    }

    void tick(){
        Pose last=pose;
        pose=bucket(++step*DT);
        emit(last);
        flight();
        if((step&1)||!active)return;
        if(mobile)move();
        active=false;
        for(auto &a:floor)if(a.h>0){
            float sink=min(a.h,a.absorb*2*DT);
            a.h-=sink; a.soil+=sink;
            active|=a.h>0;
        }
    }

    Report inspect()const{
        Report r{};
        r.in=born*MASS;
        for(int i=0;i<live;i++)r.air+=drops[i].mass;
        for(int i=0;i<N;i++){
            auto &a=floor[i];
            r.water+=a.h; r.soil+=a.soil;
            r.wet+=a.h>=.04f;
            r.mark+=a.soil>=.04f;
            r.bad+=!std::isfinite(a.h+a.soil+a.south+a.east)||a.h<0||a.soil<0;
            r.edge+=a.h>0&&(i%W==1||i%W==W-2||i/W==1||i/W==H-2);
            r.maxH=max(r.maxH,a.h);
        }
        return r;
    }
};
Spill sim;
}
#define API extern "C" __attribute__((used))
API void reset(uint32_t seed,int flow){sim.init(seed,flow);}
API void advance(int n){for(int i=0;i<n;++i)sim.tick();}
API int ticks(){return sim.step;}
API int count(){return sim.live;}
API int born(){return sim.born;}
API int landed(){return sim.landed;}
API Spill::Ring* rings(){return sim.ripples;}
API Pose* pose(){return &sim.pose;}
API Parcel* particles(){return sim.drops;}
API Report* report(){static Report r;r=sim.inspect();return &r;}

// The colour pass only samples a compact map. Measurements use full precision.
API int width(){return W;}
API int height(){return H;}
API float top(){return TOP;}
API float span(){return H*PY;}
API uint8_t* texture(){
    static uint8_t rgba[N*4];
    for(int i=0;i<N;i++){
        auto &a=sim.floor[i];
        rgba[i*4]=uint8_t(255*sat(sqrtf(.5f*a.h))+.5f);
        rgba[i*4+1]=uint8_t(255*sat(sqrtf(a.soil))+.5f);
        rgba[i*4+2]=uint8_t(255*sat(.5f+2*a.east)+.5f);
        rgba[i*4+3]=uint8_t(255*sat(.5f+2*a.south)+.5f);
    }
    return rgba;
}

// In-memory checkpoints for reverse scrubbing within this instance only.
API Spill* state(){return &sim;}
API int bytes(){return sizeof(sim);}

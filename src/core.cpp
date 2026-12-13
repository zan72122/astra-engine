#include "nagifx.hpp"
using namespace nq;
namespace {
constexpr int LIMIT=12000, BATCH=31000;
struct Particle {
    V pos,prev,vel;
    float age,life,size,noise;
    int sprite;
};
// One instance = two vertices of an axis + a perpendicular extent + material.
struct Sprite {V pos,axis;float radius,kind;V endNormal;Color c;};
static_assert(sizeof(Sprite)==12*sizeof(float));
enum Material {DOT,HAZE,GLINT,STREAK,FILAMENT,BUBBLE,BAND,GEM};
inline V cubic(V a,V b,V c,V d,float u){
    float v=1-u;
    return a*(v*v*v)+b*(3*v*v*u)+c*(3*v*u*u)+d*(u*u*u);
}
Color spectrum(float t){
    static const int colors[]={0xff83b8,0xffbe68,0xffef82,0x53ffc4,0x43ddff,0x9083ff,0xf278ff,0xff83b8};
    t=(t-floorf(t))*7;int i=min(6,int(t));
    return mix(rgb(colors[i]),rgb(colors[i+1]),t-i);
}
struct Scene {
    Emitter e;Grid grid;Random rnd;
    PointField fields[8];Collider colliders[8];int nf=0,nc=0;
    int style=0,count=0,ns=0,step=0;
    float t=0,gain=1,twist=1,light=1,flow=1;
    V target{},handle{},oldHandle{},delta{};
    bool down=false;float press=0,impulse=0;
    Particle particles[LIMIT];Sprite sprites[BATCH];
    V home(float time)const{
        if(style==1)return {880+64*sinf(1.34f*time),276+55*cosf(time*1.87f)};
        if(style==2)return {670+385*cosf(.96f*time),344+149*sinf(1.92f*time)};
        return {730,342};
    }
    // A moving backbone for the surface. Grid advection and spray are independent.
    V wave(float u,float time)const{
        V p;
        if(u<.47f)p=cubic({-46,456},{324,126},{413,690},{795,503},u/.47f);
        else if(u<.81f)p=cubic({795,503},{1148,330},{834,36},{634,223},(u-.47f)/.34f);
        else p=cubic({634,223},{487,360},{705,485},{771,323},(u-.81f)/.19f);
        p.y+=24*sinf(time*1.62f-10*u)+11*sinf(time*2.45f-18*u);
        p.x+=25*cosf(time*1.28f-9*u);
        return p+(handle-V{730,342})*(.13f+.82f*sat(u*1.75f));
    }
    V jet(float time)const{return dir(2.84f+.13f*sinf(time*1.83f));}
    void fluidStep(){
        for(int j=0;j<62;j++){
            float k=(j+.5f)/62;
            V p=wave(k,t);V tangent=(wave(k+.001f,t)-p).unit();
            grid.inject(p,tangent*(454+95*sinf(t*2+k*8)),78,.24f);
        }
        if(down)grid.inject(target,delta*84,132,.85f);
        grid.tick();
    }
    void emit(int j,int total){
        auto R=[&](float a,float b){return rnd.range(a,b);};
        float k=R(.042f,.98f);
        V a=oldHandle,b=handle,v;
        float speed=R(e.startSpeed[0],e.startSpeed[1]),scatter=R(-e.spread,e.spread);
        float z=rnd.next();int shape=DOT;
        if(style==0){
            if(down&&z<.42f){
                a=oldHandle;b=handle;v=dir(R(-PI,PI))*speed+delta*18;
            }else{
                a=wave(k,t-DT)-(handle-oldHandle)*(.13f+.82f*sat(k*1.75f));b=wave(k,t);
                V tangent=(wave(k+.001f,t)-b).unit();
                v=dir(atan2f(tangent.y,tangent.x)+scatter)*speed;
                V bias=tangent.perp()*R(-28,28);a=a+bias;b=b+bias;
                if(z>.70f)v=v-tangent.perp()*R(36,216);
            }
            shape=z>.975f?GLINT:z>.93f?BUBBLE:z<.57f?STREAK:DOT;
        }else if(style==1){
            V axis=jet(t);
            V bias=axis.perp()*R(-13,13);a=a+bias;b=b+bias;
            v=dir(atan2f(axis.y,axis.x)+scatter*(z<.45f?1.98f:.68f))*speed*(1+press*.28f);
            shape=z<.47f?STREAK:z<.965f?HAZE:DOT;
        }else{
            v=dir(PI+scatter)*speed;
            V bias=dir(R(0,TAU))*(R(1,57));a=a+bias;b=b+bias;
            shape=z<.13f?GLINT:z<.17f?BUBBLE:z<.19f?GEM:DOT;
        }
        V p=Emitter::birth(a,b,j,total);
        float sz=R(e.startSize[0],e.startSize[1]);
        if(shape==GLINT)sz*=style==2?2.86f:2.8f;
        if(shape==BUBBLE)sz*=2.2f;
        if(shape==HAZE)sz*=7.5f;
        if(shape==GEM)sz*=1.55f;
        particles[count++]={p,p,v,0,R(e.startLifetime[0],e.startLifetime[1]),sz,rnd.next(),shape};
    }
    void tick(){
        step++;t=step*DT;
        oldHandle=handle;
        V goal=down?target:home(t);
        handle=handle+(goal-handle)*(down?.162f:(style==2?.142f:.064f));
        delta=handle-oldHandle;
        press=mix(press,down?1.f:0.f,.09f);
        impulse*=.953f;
        if(e.fluid>0&&!(step&1))fluidStep();
        int total=min(LIMIT-count,e.take(gain*(1+press*.64f+impulse*2)));
        for(int j=0;j<total;j++)emit(j,total);
        float damping=expf(-e.drag*DT);
        for(int i=0;i<count;){
            auto &p=particles[i];
            if((p.age+=DT)>=p.life||p.pos.x< -320||p.pos.x>1600||p.pos.y< -380||p.pos.y>1100){
                p=particles[--count];continue;
            }
            p.prev=p.pos;
            V acc=e.gravity+e.wind;
            for(int j=0;j<nf;j++)acc=acc+fields[j].force(p.pos)*twist;
            if(style==1)acc.y+=sinf(.018f*p.pos.x+t*9+p.noise*3)*225*twist;
            if(style==2)acc.x+=sinf(t*2+p.noise*27)*30*twist;
            if(e.fluid>0)acc=acc+(grid.sample(p.pos)-p.vel)*(e.fluid*flow*(p.sprite==STREAK?1.f:.30f));
            p.vel=((p.vel+acc*DT)*damping).cap(2400);
            p.pos=p.pos+p.vel*DT;
            for(int j=0;j<nc;j++)colliders[j].resolve(p.pos,p.vel,min(p.size*.42f,6.f));
            ++i;
        }
    }
    void draw(V pos,V axis,float halfY,int type,Color c,float opacity){
        if(ns==BATCH||opacity<=.00001f||halfY<=.001f)return;
        c.a*=opacity*light;
        sprites[ns++]={pos,axis,halfY,float(type),{},c};
    }
    void point(V pos,float rad,int type,Color c,float opacity,float angle=0){
        draw(pos,dir(angle)*rad,rad,type,c,opacity);
    }
    void line(V a,V b,float width,Color c,float opacity){
        if(ns==BATCH||opacity<=.00001f||width<=.001f)return;
        V d=(b-a).unit(),end=d.perp()*width,begin=end;
        if(!d.dot(d))return;
        // Store shared cross-sections explicitly. Both adjacent quads transform the
        // same coordinates with the same vertex math, including at tight bends.
        if(ns){
            auto &prev=sprites[ns-1];
            if(prev.axis.x==a.x&&prev.axis.y==a.y&&prev.endNormal.dot(prev.endNormal)>0){
                V n=prev.endNormal.unit()+d.perp();
                if(n.dot(n)>.01f){
                    V bisector=n.unit();
                    float scale=.5f*(prev.endNormal.mag()+width)/max(.67f,bisector.dot(d.perp()));
                    begin=prev.endNormal=bisector*scale;
                }
            }
        }
        c.a*=opacity*light;
        sprites[ns++]={a,b,begin.x,begin.y,end,c};
    }
    void sky(float now){
        Random r{884981};
        for(int i=0;i<420;i++){
            float k=r.next(),h=r.next(),s=r.next(),phase=r.next()*TAU;
            V p={k*1910-315+14*cosf(now*.2f+phase),h*1170-220+24*sinf(now*.21f+phase)};
            Color c=style==0?rgb(0x56dfff):style==1?rgb(0xffae79):spectrum(k);
            float alpha=(.42f+.19f*sinf(now*(1+s)+phase));
            if(i<60)point(p,5+29*s,HAZE,c,.09f*alpha);
            else if(style==1) {
                p.x=1595-fmodf(k*1910+now*(106+210*s),1910.f);
                draw(p,jet(now)*(s*24+3),.72f,STREAK,c,.36f*alpha);
            }else point(p,1.5f+2.7f*s,i%18==0?GLINT:DOT,c,alpha);
        }
    }
    void water(float now){
        // Connected strokes follow moving normals. Sample grid velocity along the guide.
        V guide[129],normal[129],warp[129];
        for(int i=0;i<=128;i++){
            float u=i/128.f;
            guide[i]=wave(u,now);
            normal[i]=(wave(u+.001f,now)-guide[i]).unit().perp();
            warp[i]=grid.sample(guide[i])*.048f*flow;
        }
        for(int j=0;j<42;j++){
            float z=j/42.f,phase=j*2.39996f;
            V last{};
            for(int i=0;i<=128;i++){
                float u=i/128.f;
                float width=36+27*sq(sinf(6*u+now*.9f+phase))+(j%7==0?43:0);
                float offset=width*(sinf(11*u+phase+now*1.31f)+.19f*cosf(38*u-now*2.9f+phase))*twist;
                V p=guide[i]+normal[i]*offset+warp[i]*(1+.55f*sinf(phase));
                if(i){
                    float fade=sat(u*5)*sat((1-u)*12)*(.47f+.48f*sinf(18*u+phase-now*3.45f));
                    Color c=mix(rgb(0x0954ff),rgb(0x35ffed),.5f+.49f*cosf(phase+u*6));
                    float r=j<10?14+18*z:j<21?2.4f+z*4:.65f+1.3f*sq(sinf(phase+u*8));
                    line(last,p,r,c,fade*(j<10?.145f:j<21?.34f:.86f));
                }last=p;
            }
        }
        point(guide[76],318,HAZE,rgb(0x006cff),.25f);
    }
    void fire(float now){
        V axis=jet(now),n=axis.perp();
        float len=(713+45*sinf(now*4))*(1+press*.28f);
        point(handle,202,HAZE,rgb(0xff4509),.82f);
        draw(handle+axis*240,axis*503,184,HAZE,rgb(0xff3a08),.61f);
        for(int j=0;j<36;j++){
            float phi=j*2.39996f,sign=j%2?-1.f:1.f;
            float reach=.51f+.29f*cosf(phi)+.19f*sinf(4*now+phi);
            if(j>27)reach=.98f+.12f*cosf(phi);
            V last{};
            for(int i=0;i<=96;i++){
                float s=i/96.f,u=s*reach;
                float wind=sinf(u*18-now*7+phi)*.57f+.29f*cosf(25*u-now*11+phi*2)+.13f*sinf(55*u-now*15);
                float y=(12+124*u)*wind*twist+(j>27?sign*99*sinf(3*u):0);
                V p=handle+axis*(u*len)+n*(y+26*u*sinf(8*u-now*3));
                Color col=mix(rgb(0xffcf57),rgb(0xff2406),sat(u*3));
                if(i)line(last,p,(j>27?1.65f:10+19*sq(cosf(phi)))*(1-s*.87f),col,(1-s)*(j>27?.72f:.16f));
                last=p;
            }
        }
        for(int j=0;j<3;j++){
            float r=39+14*j+3*sinf(6*now+j);
            V last{};
            for(int i=0;i<=88;i++){
                float a=i*TAU/88+now*(j-1)*1.7f;
                V p=handle+axis*(12*j+cosf(a)*r*.37f)+n*(sinf(a)*r);
                if(i&&(j==0||i%22<15))line(last,p,1.4f,rgb(0xffaf54),.8f-j*.18f);
                last=p;
            }
        }
        draw(handle+axis*37,axis*130,32,HAZE,rgb(0xffedac),1.3f);
        draw(handle,axis*58,3,STREAK,rgb(0xfff399),1.4f);
        draw(handle,n*100,1.9f,STREAK,rgb(0xffdb7c),1);
    }
    void glitter(float now){
        for(int j=0;j<18;j++){
            V last{};
            for(int i=0;i<=148;i++){
                float u=i/148.f,h=now-u*5.4f;
                V v=home(h);
                V n=(home(h+.01f)-v).unit().perp();
                V p=v+(handle-home(now))*sq(1-u)+n*((j%9-4)*(7+2.5f*sinf(11*u+now))*twist+8*sinf(u*16+now));
                Color c=spectrum(j%9/10.f+u*.32f);
                c.r=sq(c.r);c.g=sq(c.g);c.b=sq(c.b);
                if(i)line(last,p,j<9?13:2.7f,c,(j<9?.101f:.51f)*(1-u));
                last=p;
            }
        }
        point(handle,110,HAZE,rgb(0xff6bd1),.86f);
        point(handle,53,GLINT,rgb(0xffeba6),1.55f,.14f*sinf(now));
        point(handle,27,GEM,rgb(0xffc845),1.55f,now*.5f);
    }
    void frame(float alpha){
        ns=0;float now=t-(1-alpha)*DT;sky(now);
        if(style==0)water(now);else if(style==1)fire(now);else glitter(now);
        for(int i=0;i<count;i++){
            auto &p=particles[i];float u=p.age/p.life;
            V x=mix(p.prev,p.pos,alpha);float r=p.size*e.sizeOverLifetime.at(u);
            Color c=e.colorOverLifetime.at(u);
            if(style==2){Color col=spectrum(.96f*p.noise+u*.23f);
                c={c.r*sq(col.r),c.g*sq(col.g),c.b*sq(col.b),c.a};}
            float pulse=.66f+.34f*sinf(now*5.1f+32*p.noise);
            if(p.sprite==STREAK){
                float l=p.vel.mag()*(style==1?.024f:.018f);
                draw(x,p.vel.unit()*(l+r),r*.45f,STREAK,c,style==1?.68f:.86f);
            }else if(p.sprite==HAZE)point(x,r,HAZE,c,.10f);
            else if(p.sprite==GLINT||p.sprite==GEM){
                float a=.33f*sinf(p.noise*18+now);
                point(x,r*(.72f+.56f*pulse),p.sprite,c,(style==2?1.23f:1.62f)*pulse,a);
                point(x,2.6f*r,HAZE,c,(style==2?.19f:.34f)*pulse);
            }else if(p.sprite==BUBBLE)point(x,r,BUBBLE,c,.74f);
            else point(x,r,DOT,c,pulse*(style==2?1.15f:1.38f));
        }
    }
};
Scene world;
}
// One module instance per authoring slot. Mutable storage stays inside WASM.
#define API extern "C" __attribute__((used))
API void reset(int style,uint32_t seed){
    auto &w=world; w.style=clamp(style,0,2);w.rnd.s=seed?seed:1;
    w.count=w.ns=w.step=w.nc=w.nf=0;w.t=w.press=w.impulse=0;w.down=false;
    w.e=Emitter{};w.handle=w.home(0);
    std::fill_n(w.grid.u,Grid::N,V{});
}
API void emitter(float rate,float l0,float l1,float v0,float v1,float s0,float s1,float spread,float drag,float gx,float gy,float wx,float wy,float fluid){
    auto &e=world.e;
    e.rateOverTime=rate;e.startLifetime[0]=l0;e.startLifetime[1]=l1;e.startSpeed[0]=v0;e.startSpeed[1]=v1;
    e.startSize[0]=s0;e.startSize[1]=s1;e.spread=spread*PI/180;e.drag=drag;
    e.gravity={gx,gy};e.wind={wx,wy};e.fluid=fluid;
}
API void colorKey(float t,int hex,float a){world.e.colorOverLifetime.add(t,rgb(hex,a));}
API void sizeKey(float t,float size){world.e.sizeOverLifetime.add(t,size);}
API void field(float x,float y,float radius,float pull,float vortex){
    if(world.nf<8)world.fields[world.nf++]={{x,y},radius,pull,vortex};
}
API void collider(int type,float x,float y,float w,float h,float bounce,float friction){
    if(world.nc<8)world.colliders[world.nc++]={type,{x,y},{w,h},bounce,friction};
}
API void tune(float rate,float twist,float light,float flow){
    world.gain=rate;world.twist=twist;world.light=light;world.flow=flow;
}
API void pointer(float x,float y,int active){
    if(active&&!world.down)world.impulse=1;
    world.target={x,y};world.down=active;
}
API void advance(int n){for(int i=0;i<n;i++)world.tick();}
API int render(float alpha){world.frame(alpha);return world.ns;}
API float *data(){return reinterpret_cast<float*>(world.sprites);}
API int count(){return world.count;}
API int ticks(){return world.step;}
API float maxGridSpeed(){float m=0;for(V v:world.grid.u)m=max(m,v.mag());return m;}
API int probe(int baseline){
    // An isolated, magnified test of the same sampler, with all forces disabled.
    auto &w=world;w.ns=0;
    Color c=w.e.colorOverLifetime.at(.41f);c.a=1;
    if(baseline>=2){
        for(int i=0;i<60;i++){
            V a={160+16.f*i,360},b=a+V{16,0};
            if(baseline==3)w.draw((a+b)*.5f,{8.48f,0},12,FILAMENT,c,.38f);
            else w.line(a,b,12,c,.38f);
        }
        return w.ns;
    }
    w.point({160,360},8,DOT,c,1);
    for(int k=0;k<5;k++){
        V a={160+192.f*k,360},b=a+V{192,0};
        for(int i=0;i<32;i++)w.point(baseline?b:Emitter::birth(a,b,i,32),8,DOT,c,1);
    }
    return w.ns;
}
API void editColor(int i,int hex){
    auto &curve=world.e.colorOverLifetime;
    if(i>=0&&i<curve.n)curve.keys[i].val=rgb(hex,curve.keys[i].val.a);
}
// Standalone two-drop experiment. No leaf shading or optical refraction.
namespace { Drop drops[2]; }
API void dropSet(int i,float x,float y,float vx,float vy,float r){
    if(i==0||i==1)drops[i]={{x,y},{vx,vy},max(0.f,r)};
}
API int dropMerge(){return drops[0].merge(drops[1]);}
API float dropRadius(int i){return (i==0||i==1)?drops[i].radius:0;}
API float dropRollX(float slope,float pinning,int steps){
    for(int i=0;i<clamp(steps,0,12000);++i)drops[0].roll({slope,0},pinning,DT);
    return drops[0].pos.x;
}

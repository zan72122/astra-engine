#pragma once
#include <cmath>
#include <cstdint>
#include <algorithm>
namespace nq {
using std::min; using std::max; using std::clamp;
constexpr float PI=3.14159265f, TAU=2*PI, DT=1.f/120;
inline float sat(float f){return clamp(f,0.f,1.f);}
inline float sq(float f){return f*f;}
struct V {
    float x=0, y=0;
    V operator+(V b)const{return {x+b.x,y+b.y};}
    V operator-(V b)const{return {x-b.x,y-b.y};}
    V operator*(float b)const{return {x*b,y*b};}
    V perp()const{return {-y,x};}
    float dot(V b)const{return x*b.x+y*b.y;}
    float mag()const{return sqrtf(dot(*this));}
    V unit()const{return *this*(1.f/max(.00001f,mag()));}
    V cap(float m)const{return dot(*this)>m*m?unit()*m:*this;}
};
inline V dir(float a){return {cosf(a),sinf(a)};}
template<class T> inline T mix(T a,T b,float t){return a*(1-t)+b*t;}
struct Color{
    float r=1,g=1,b=1,a=1;
    Color operator+(Color c)const{return {r+c.r,g+c.g,b+c.b,a+c.a};}
    Color operator*(float s)const{return {r*s,g*s,b*s,a*s};}
};
inline Color rgb(int x,float a=1){return {((x>>16)&255)/255.f,((x>>8)&255)/255.f,(x&255)/255.f,a};}
struct Random {
    uint32_t s=1;
    float next(){s^=s<<13;s^=s>>17;s^=s<<5;return (s>>8)*(1.f/16777216);}
    float range(float a,float b){return mix(a,b,next());}
};
template<class T> struct Curve {
    struct Key {float t; T val;};
    Key keys[8];int n=0;
    void add(float t,T v){if(n<8) keys[n++]={t,v};}
    T at(float u)const{
        if(!n)return T{};
        if(u<=keys[0].t)return keys[0].val;
        for(int i=1;i<n;i++)if(u<=keys[i].t){
            auto a=keys[i-1],b=keys[i];
            return mix(a.val,b.val,(u-a.t)/max(1.e-6f,b.t-a.t));
        }
        return keys[n-1].val;
    }
};
struct PointField {
    V center;float radius,radial,vortex;
    V force(V p)const{
        V d=center-p;float m=d.mag();
        return (d*radial-d.perp()*vortex)*(sq(sat(1-m/radius))/max(m,4.f));
    }
};
struct Collider {
    int type; V c,half; float bounce,friction;
    // Signed distance in logical pixels. Floor, circle, axis-aligned box.
    void resolve(V &p,V &v,float r)const{
        V d=p-c, n={0,-1};float pen=d.y+r;
        if(type==1){
            float m=d.mag(); if(m>1.e-5f)n=d*(1/m);
            pen=half.x+r-m;
        }else if(type==2){
            V q={fabsf(d.x)-half.x,fabsf(d.y)-half.y};
            V s={d.x<0?-1.f:1.f,d.y<0?-1.f:1.f};
            V outside={max(0.f,q.x)*s.x,max(0.f,q.y)*s.y};
            if(outside.dot(outside)>1.e-10f){n=outside.unit();pen=r-outside.mag();}
            else {n=q.x>q.y?V{s.x,0}:V{0,s.y};pen=r-max(q.x,q.y);}
        }
        if(pen<=0)return;
        p=p+n*pen;float vn=v.dot(n);
        if(vn<0)v=(v-n*vn)*(1-friction)-n*(bounce*vn);
    }
};
// Velocities in world px/s. Boundary cells are fixed at zero.
struct Grid {
    static constexpr int W=96,H=54,N=W*H;
    static constexpr float scale=W/1280.f;
    V u[N]{},tmp[N]{}; float div[N]{},p[N]{},p2[N]{};
    V sample(V pos)const{
        float x=clamp(pos.x*scale,0.f,W-1.001f),y=clamp(pos.y*scale,0.f,H-1.001f);
        int i=int(x)+int(y)*W; x-=int(x);y-=int(y);
        return mix(mix(u[i],u[i+1],x),mix(u[i+W],u[i+W+1],x),y);
    }
    void inject(V pos,V vel,float r,float amount){
        V a=pos*scale; r*=scale;
        for(int y=max(1,int(a.y-r));y<=min(H-2,int(a.y+r));++y)
        for(int x=max(1,int(a.x-r));x<=min(W-2,int(a.x+r));++x){
            V d=V{float(x),float(y)}-a; float k=sat(1-d.dot(d)/(r*r));
            V &v=u[y*W+x]; v=mix(v,vel,k*k*amount).cap(820);
        }
    }
    void tick(){
        for(int y=1;y<H-1;++y)for(int x=1;x<W-1;++x){
            int i=y*W+x;V a={x/scale,y/scale};
            tmp[i]=sample(a-u[i]*(2*DT))*.989f;
        }
        for(int y=1;y<H-1;++y)for(int x=1;x<W-1;++x){
            int i=y*W+x;
            div[i]=-.5f*(tmp[i+1].x-tmp[i-1].x+tmp[i+W].y-tmp[i-W].y);
            p[i]=0;
        }
        float *a=p,*b=p2;
        for(int k=0;k<8;++k){
            for(int y=1;y<H-1;++y)for(int x=1;x<W-1;++x){
                int i=y*W+x;
                b[i]=.25f*(div[i]+a[i+1]+a[i-1]+a[i+W]+a[i-W]);
            }
            std::swap(a,b);
        }
        for(int y=1;y<H-1;++y)for(int x=1;x<W-1;++x){
            int i=y*W+x;
            u[i]=(tmp[i]-V{a[i+1]-a[i-1],a[i+W]-a[i-W]}*.5f).cap(820);
        }
    }
};
struct Emitter {
    float rateOverTime=0,startLifetime[2]{},startSpeed[2]{},startSize[2]{},spread=0,drag=0;
    V gravity,wind;float fluid=0,remainder=0;
    Curve<float> sizeOverLifetime;
    Curve<Color> colorOverLifetime;
    int take(float factor){
        remainder+=rateOverTime*factor*DT;
        int n=int(remainder);remainder-=n;return n;
    }
    // Location of a birth within a moving source's fixed simulation step.
    static V birth(V from,V to,int j,int count){
        return mix(from,to,float(j+1)/count);
    }
};
} // nq

namespace nq {
// Isolated C01 building block. Equal density, spherical volume proxy.
// A successful merge consumes other. The caller owns pair search and removal.
struct Drop {
    V pos,vel;float radius;
    float volume()const{return radius*radius*radius;}
    bool merge(Drop &other){
        if(&other==this||radius<=0||other.radius<=0)return false;
        V d=pos-other.pos;
        if(d.dot(d)>sq(radius+other.radius))return false;
        float a=volume(),b=other.volume(),share=b/(a+b);
        pos=mix(pos,other.pos,share);vel=mix(vel,other.vel,share);
        radius=cbrtf(a+b);other.radius=0;return true;
    }
    void roll(V slope,float pinning,float dt){
        if(radius<=0)return;
        // Empirical static threshold. Larger drops overcome pinning more easily.
        float pull=max(0.f,slope.mag()-pinning/radius);
        vel=(vel+slope.unit()*(pull*dt))*expf(-1.2f*dt);
        pos=pos+vel*dt;
    }
};
}

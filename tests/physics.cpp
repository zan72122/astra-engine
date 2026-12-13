#include "../src/nagifx.hpp"
#include <cassert>
#include <cstdio>
using namespace nq;
int main(){
    auto near=[](float a,float b){return fabsf(a-b)<.0001f;};
    int tested=0;
    for(int type=0;type<3;type++)for(int slide=0;slide<2;slide++){
        Collider obstacle={type,{0,type==0?0.f:10.f},{10,10},slide?0.f:.5f,.25f};
        V p{0,-1},v{4,8};obstacle.resolve(p,v,2);
        assert(near(p.y,-2)&&near(v.y,slide?0:-4)&&near(v.x,3));tested++;
    }
    printf("floor/circle/box: %d response checks passed\n",tested);
    PointField f{{100,0},200,100,0};
    assert(f.force({0,0}).x>0); f.radial=-100;assert(f.force({0,0}).x<0);
    f.radial=0;f.vortex=200;assert(f.force({0,0}).y<0);
    assert(f.force({100,0}).mag()==0&&f.force({500,0}).mag()==0);
    Curve<float> ramp;ramp.add(0,0);ramp.add(.5f,2);ramp.add(1,0);
    assert(near(ramp.at(.25f),1)&&near(ramp.at(.75f),1));
    Emitter e;e.rateOverTime=13;int born=0;for(int i=0;i<1200;i++)born+=e.take(1);
    assert(abs(born-130)<=1);
    Grid g;float peak=0;
    for(int t=0;t<1800;t++){
        g.inject({640+380*cosf(t*.017f),360+160*sinf(t*.011f)},dir(t*.012f)*2400,110,.8f);
        g.tick();
        for(V v:g.u){float s=v.mag();assert(std::isfinite(s)&&s<=820.001f);peak=max(peak,s);}
    }
    printf("grid: 1800 updates x %d cells, max speed %.6f px/s\n",Grid::N,peak);
    float err=0;int joins=0;
    for(int i=1;i<=32;++i)for(int j=1;j<=32;++j){
        Drop a{{0,0},{-1,1},float(i)},b{{float(i+j+1),0},{1,1},float(j)};
        assert(!a.merge(b));b.pos.x-=1;
        float vol=a.volume()+b.volume(),mv=b.volume()-a.volume();
        assert(a.merge(b));assert(near(a.vel.x,mv/vol)&&near(a.vel.y,1));
        err=max(err,fabsf(a.volume()-vol)/vol);
        assert(!a.merge(b));joins++;
    }
    assert(err<.000001f);
    Drop x{{0,0},{0,0},5},y{{8,0},{0,0},5};
    for(int j=0;j<120;j++)x.roll({85,0},500,DT);
    assert(x.pos.x==0);assert(x.merge(y));
    for(int j=0;j<120;j++)x.roll({85,0},500,DT);
    assert(x.pos.x>4);
    printf("drops: %d joined, largest relative volume error %.9g, travel %.4f px in 1 s\n",joins,err,x.pos.x-4);
}

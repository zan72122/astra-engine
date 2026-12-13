// Compile independently of Emscripten for fixed-tick conservation tests.
#include "spill.cpp"
#include <cassert>
#include <cstdio>
int main(){
    for(int flow=0;flow<=1;flow++){
        reset(72122,flow);
        double maxErr=0;
        int peak=0,edge=0,bad=0,area3=0,area4=0;
        printf("flow %d\n time live born air water soil area trace peakH\n",flow);
        for(int k=1;k<=1440;k++){
            advance(1);auto r=*report();
            double err=std::abs(r.in-r.air-r.water-r.soil)/std::max(1.,r.in);
            maxErr=max(err,maxErr);
            peak=max(peak,count());edge+=r.edge;bad+=r.bad;
            if(k==360)area3=r.wet;
            if(k==480)area4=r.wet;
            if(k%120==0)printf("%5.1f %4d %4d %5.0f %8.2f %8.2f %5d %5d %6.2f\n",k/120.,count(),born(),r.air,r.water,r.soil,r.wet,r.mark,r.maxH);
        }
        printf("peak %d edge %d bad %d/%d max relative error %.9g\n",peak,edge,bad,N*1440,maxErr);
        assert(maxErr<1.e-5&&bad==0&&peak<LIMIT&&edge==0);
        assert((area4>area3)==bool(flow));
    }
}

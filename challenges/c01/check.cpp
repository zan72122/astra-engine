#include "drops.cpp"
#include <cassert>
#include <cstdio>

int main() {
    for (int bridge : {0, 1}) {
        reset(bridge);
        advance(84);
        assert(contact() < 0 && distanceA() == -26 && distanceB() == -6);
        float lastGap = distanceB()-distanceA()-10;
        while (contact() < 0 && ticks() < 360) {
            lastGap = distanceB()-distanceA()-10;
            advance(1);
        }
        assert(lastGap > 0 && contact() > 84);
        while (joined() < 0 && ticks() < 360) {
            assert(distanceB()-distanceA() <= 10 && radiusA()==5 && radiusB()==5);
            assert(progress() >= 0 && progress() < 1);
            advance(1);
        }
        assert(joined() == contact() + bridge*neckTicks && radiusB() == 0);
        double error = fabs(pow(double(radiusA()),3)/250-1);
        assert(error < 1e-6);
        printf("bridge=%d contact=%d joined=%d err=%.9g x=%.4f",bridge,contact(),joined(),error,distanceA());
        float prev = distanceA();
        int end = -1;
        while(ticks() < 1080) {
            advance(1);
            assert(distanceA() >= prev && distanceA() <= 30 && radiusB() == 0);
            if (ticks()==360 || ticks()==900) {
                const int mid = (mapHeight()/2)*mapWidth()+mapWidth()/2;
                if (ticks()==360) assert(wetMap()[mid] > 0);
                else assert(wetMap()[mid] == 0);
            }
            if (distanceA() == 30 && end < 0) end = ticks();
            prev = distanceA();
        }
        assert(end > joined());
        printf(" tip=%d\n",end);
    }
}

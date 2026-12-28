#ifndef LAMINA_EDGE_RESPONSE_HPP
#define LAMINA_EDGE_RESPONSE_HPP

// Extra vote from edge_order.py. The legacy density calculation runs first.
// The warped 129 x 96 x 96 view belongs to this call. Reuse it as scratch.
#include <math.h>

namespace edge {
struct Result {
    double score, confidence, edge_1, edge_2, curvature;
    bool abstain, near_vertical_axis;
};

inline Result evaluate(float* view, double mu, double scale,
                       double density, float axial) noexcept {
    constexpr int width=96, plane=96*96, samples=96*36*36;
    // The stencils are centred at w=16..111 and u,v=12,14,...,82.
    // Only the interior and its depth-4 / lateral-2 halo can contribute.
    for (int w=12; w<116; ++w) for (int u=10; u<85; ++u) {
        float* p=view+w*plane+u*width;
        // The odd/odd sublattice is never addressed by these stencils.
        for (int v=10; v<85; v+=1+(u&1)) {
            const double x=(p[v]-mu)/scale;
            p[v]=x< -3. ? -3.f : (x>3. ? 3.f : float(x));
        }
    }

    double first=0., second=0., curve=0.;
    for (int w=16; w<112; ++w) for (int u=12; u<84; u+=2) {
        const float* p=view+w*plane+u*width+12;
        for (int v=12; v<84; v+=2,p+=2) {
            const float forward=p[3*plane]-p[plane], backward=p[-plane]-p[-3*plane];
            const float difference=backward*backward-forward*forward;
            const auto response=[p,difference](int h) noexcept {
                const float du=p[h*width]-p[-h*width];
                const float dv=p[h]-p[-h];
                const float dw=p[h*plane]-p[-h*plane];
                const float gu=du*du, gv=dv*dv, gw=dw*dw;
                return ((gv-gu)/(.25f+gu+gv+gw))*difference;
            };
            first+=response(1);
            second+=response(2);
            const float center=2.f*p[0];
            const float cu=p[2*width]+p[-2*width]-center;
            const float cv=p[2]+p[-2]-center;
            const float cw=p[2*plane]+p[-2*plane]-center;
            const float mixed=(p[2*width+2]-p[2*width-2]-p[-2*width+2]+p[-2*width-2])*.25f;
            const float directional=(cv*cv-cu*cu)/(.25f+cu*cu+cv*cv+cw*cw+2.f*mixed*mixed);
            curve+=directional*(p[4*plane]-p[-4*plane]);
        }
    }
    const double e1=first/samples, e2=second/samples, curvature=curve/samples;
    const double score=(density+e1+e2+.25*curvature)/3.25;
    return {score, fabs(score), e1, e2, curvature, fabs(score)<.001, fabsf(axial)>.9f};
}
} // namespace edge
#endif

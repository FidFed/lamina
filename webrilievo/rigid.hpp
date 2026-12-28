#ifndef VESUVIUS_RIGID_HPP
#define VESUVIUS_RIGID_HPP

// Rigid recto hypothesis for one private 128^3 uint8 crop, ZYX with X fastest.
// C++17, CPU, no global state, model weights, filenames, labels or dependencies.
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#include <math.h>

namespace rigid {
inline constexpr size_t cube_bytes = 128u * 128u * 128u;

struct Result {
    double normal_zyx[3];
    double score;
    bool ambiguous;
};
enum class Status { ok, bad_input, uniform, allocation_failed };

namespace detail {
struct Frame { float n[3], u[3], v[3]; };
struct Xrow { int16_t mean[60], diff[60]; };
struct Plane { int16_t mean[3600], dy[3600], dx[3600]; };

// Apply [1 2 1] and its central difference [-1 -2 0 2 1] separably.
// The sampled region is fully interior. Dropping the common 1/64 factor
// scales all tensor entries equally. 64-bit integer accumulation is exact.
inline void tensor(const uint8_t* src, double m[3][3]) noexcept {
    Plane ring[5];
    Xrow rows[128];
    int64_t zz=0, zy=0, zx=0, yy=0, yx=0, xx=0;
    for (int z=2; z<=124; ++z) {
        for (int y=2; y<=124; ++y) {
            const uint8_t* p=src+(z*128+y)*128+4;
            for (int i=0; i<60; ++i, p+=2) {
                rows[y].mean[i]=int16_t(p[-1]+2*p[0]+p[1]);
                rows[y].diff[i]=int16_t(p[2]-p[-2]+2*(p[1]-p[-1]));
            }
        }
        Plane& out=ring[z%5];
        for (int j=0; j<60; ++j) {
            const Xrow* r=rows+4+2*j;
            for (int i=0; i<60; ++i) {
                const int k=j*60+i;
                out.mean[k]=int16_t(r[-1].mean[i]+2*r[0].mean[i]+r[1].mean[i]);
                out.dy[k]=int16_t(r[2].mean[i]-r[-2].mean[i]+2*(r[1].mean[i]-r[-1].mean[i]));
                out.dx[k]=int16_t(r[-1].diff[i]+2*r[0].diff[i]+r[1].diff[i]);
            }
        }
        if (z<6 || z%2) continue;
        const Plane &a=ring[(z-4)%5], &b=ring[(z-3)%5], &c=ring[(z-2)%5], &d=ring[(z-1)%5];
        for (int k=0; k<3600; ++k) {
            const int gz=out.mean[k]-a.mean[k]+2*(d.mean[k]-b.mean[k]);
            const int gy=b.dy[k]+2*c.dy[k]+d.dy[k];
            const int gx=b.dx[k]+2*c.dx[k]+d.dx[k];
            zz+=gz*gz; zy+=gz*gy; zx+=gz*gx;
            yy+=gy*gy; yx+=gy*gx; xx+=gx*gx;
        }
    }
    m[0][0]=double(zz); m[0][1]=m[1][0]=double(zy); m[0][2]=m[2][0]=double(zx);
    m[1][1]=double(yy); m[1][2]=m[2][1]=double(yx); m[2][2]=double(xx);
}

// Symmetric Jacobi eigensolver. Largest diagonal wins, last index on ties.
inline Frame frame(double m[3][3]) noexcept {
    double q[3][3]={{1,0,0},{0,1,0},{0,0,1}};
    const double eps=(m[0][0]+m[1][1]+m[2][2])*1.e-16;
    for (int sweep=0; sweep<16; ++sweep) {
        bool changed=false;
        for (int i=0; i<2; ++i) for (int j=i+1; j<3; ++j) {
            const double b=m[i][j];
            if (fabs(b)<=eps) continue;
            const double tau=(m[j][j]-m[i][i])/(2*b);
            const double t=copysign(1.,tau)/(fabs(tau)+sqrt(1.+tau*tau));
            const double c=1./sqrt(1.+t*t), s=c*t;
            m[i][i]-=t*b; m[j][j]+=t*b;
            m[i][j]=m[j][i]=0.;
            const int k=3-i-j;
            const double a=m[k][i], d=m[k][j];
            m[k][i]=m[i][k]=c*a-s*d;
            m[k][j]=m[j][k]=s*a+c*d;
            for (int r=0; r<3; ++r) {
                const double x=q[r][i], y=q[r][j];
                q[r][i]=c*x-s*y; q[r][j]=s*x+c*y;
            }
            changed=true;
        }
        if (!changed) break;
    }
    int e=0;
    for (int i=1; i<3; ++i) if (m[i][i]>=m[e][e]) e=i;
    Frame f{};
    int anchor=0;
    for (int i=0; i<3; ++i) {
        f.n[i]=float(q[i][e]);
        if (fabsf(f.n[i])>fabsf(f.n[anchor])) anchor=i;
    }
    if (f.n[anchor]>0) for (float& x : f.n) x=-x;
    const int axis=fabsf(f.n[0])<.9f ? 0 : 2;
    float length2=0;
    for (int i=0; i<3; ++i) {
        f.u[i]=(i==axis ? 1.f : 0.f)-f.n[i]*f.n[axis];
        length2+=f.u[i]*f.u[i];
    }
    const float length=sqrtf(length2);
    for (float& x : f.u) x/=length;
    for (int i=0; i<3; ++i) {
        const int j=(i+1)%3, k=(i+2)%3;
        f.v[i]=f.n[j]*f.u[k]-f.n[k]*f.u[j];
    }
    return f;
}

// align_corners=True, reflection around the centres of the end voxels.
// The farthest grid point is less than 93 voxels from the cube centre.
// One reflection per coordinate is therefore sufficient.
inline float reflect(float p) noexcept {
    const float normalized=p*(2.f/127.f)-1.f;
    float t=fabsf((normalized+1.f)*.5f*127.f);
    return t>127.f ? 254.f-t : t;
}

inline float sample(const uint8_t* src, float z, float y, float x) noexcept {
    const int zi=int(z), yi=int(y), xi=int(x);
    const int a=zi<127 ? zi : 126, b=yi<127 ? yi : 126, c=xi<127 ? xi : 126;
    const uint8_t* p=src+(a*128+b)*128+c;
    const float lz=float(a+1)-z, hz=z-float(a);
    const float ly=float(b+1)-y, hy=y-float(b);
    const float lx=float(c+1)-x, hx=x-float(c);
    float val=p[0]*(lx*ly*lz);
    val+=p[1]*(hx*ly*lz);
    val+=p[128]*(lx*hy*lz);
    val+=p[129]*(hx*hy*lz);
    p+=16384;
    val+=p[0]*(lx*ly*hz);
    val+=p[1]*(hx*ly*hz);
    val+=p[128]*(lx*hy*hz);
    val+=p[129]*(hx*hy*hz);
    return val>255.f ? 255.f : val;
}

inline double statistic(const float* view,double sum,double* stats=nullptr) noexcept {
    constexpr int width=96, plane=width*width, count=129*plane;
    const double mu=sum/count;
    double variance=0;
    for (int i=0; i<count; ++i) {
        const double a=view[i]-mu;
        variance+=a*a;
    }
    const double sd=sqrt(variance/count);
    const double scale=sd>1.e-5 ? sd : 1.e-5;
    if(stats) {stats[0]=mu; stats[1]=scale;}
    // The statistic uses samples one step to either side, plus depth +/-3.
    // Normalize only the neighbours it actually reads.
    const auto norm=[mu,scale](float value) noexcept {
        const double x=(value-mu)/scale;
        return x< -3. ? -3.f : (x>3. ? 3.f : float(x));
    };
    double acc=0;
    for (int i=16; i<129-16; i+=2) for (int j=10; j<width-10; j+=2) {
        const float* p=view+(i*width+j)*width+10;
        for (int k=10; k<width-10; k+=2, p+=2) {
            const float gu=norm(p[width])-norm(p[-width]);
            const float gv=norm(p[1])-norm(p[-1]);
            const float gw=norm(p[plane])-norm(p[-plane]);
            const float orientation=(gu*gu-gv*gv)/(.25f+gu*gu+gv*gv+gw*gw);
            acc+=-orientation*(norm(p[3*plane])-norm(p[-3*plane]));
        }
    }
    return acc/(49*38*38);
}
inline double score(const uint8_t* src, const Frame& f, float* view) noexcept {
    constexpr int width=96;
    double sum=0;
    for (int i=0; i<129; ++i) for (int j=0; j<width; ++j) {
        const float w=float(i-64), u=float(j)-47.5f;
        const float z=w*f.n[0]+u*f.u[0];
        const float y=w*f.n[1]+u*f.u[1];
        const float x=w*f.n[2]+u*f.u[2];
        float* row=view+(i*width+j)*width;
        for (int k=0; k<width; ++k) {
            const float v=float(k)-47.5f;
            row[k]=sample(src,reflect(z+v*f.v[0]+63.5f),reflect(y+v*f.v[1]+63.5f),
                          reflect(x+v*f.v[2]+63.5f));
            sum+=row[k];
        }
    }
    return statistic(view,sum);
}
} // namespace detail

// On any error, leave the caller's result unchanged. No I/O or retained state.
inline Status estimate(const uint8_t* data, size_t size, Result& result) noexcept {
    if (!data || size!=cube_bytes) return Status::bad_input;
    size_t i=1;
    while (i<size && data[i]==data[0]) ++i;
    if (i==size) return Status::uniform;
    double m[3][3];
    detail::tensor(data,m);
    const detail::Frame f=detail::frame(m);
    float* buffer=static_cast<float*>(malloc(129u*96u*96u*sizeof(float)));
    if (!buffer) return Status::allocation_failed;
    const double s=detail::score(data,f,buffer);
    free(buffer);
    double length2=0.;
    for (float x : f.n) length2+=double(x)*x;
    const double factor=(s>=0 ? 1. : -1.)/sqrt(length2);
    for (int j=0; j<3; ++j) result.normal_zyx[j]=factor*f.n[j];
    result.score=s;
    result.ambiguous=fabs(s)<.003;
    return Status::ok;
}
} // namespace rigid
#endif

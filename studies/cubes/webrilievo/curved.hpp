#ifndef LAMINA_CURVED_HPP
#define LAMINA_CURVED_HPP
// C++17 orientation of one local 128^3 uint8 CT block. Z,Y,X indexing.
// Reference: atlas.py, corridor.py, lamina.py and recto.py in this package.
// No shared mutable state. The scratch area is local to each call.
#include "rigid.hpp"
#include "edge.hpp"

namespace curved {
namespace detail {
using rigid::detail::Frame;
constexpr int N=32, NN=N*N, V=N*NN;
struct Matrix {float c[6];};
struct Slice {int16_t m[128*128],dx[128*128],dy[128*128];};
struct Row {int16_t m[128],dx[128];};
struct Work {
    static void* operator new(size_t n) noexcept {return malloc(n);}
    static void operator delete(void* p) noexcept {free(p);}
    Slice slices[5];
    Row rows[128];
    Matrix a[V],b[V];
    double rhs[V],swap[V],basis[NN],eigen[N];
    float surface[V];
    float view[129*96*96];
};

// Each derivative is a difference of two [1 2 1]^3 means. Computing
// numerators first is exact, with a bound of 16320 on any derivative.
// Pool their six products over 4^3 blocks, omitting a two-voxel rim.
inline void local_tensors(const uint8_t* src,Work& t) noexcept {
    for (int i=0;i<V;++i) t.a[i]=Matrix{};
    for(int z=0;z<128;++z){
        for(int y=0;y<128;++y){
            const auto* p=src+(z*128+y)*128;
            auto& row=t.rows[y];
            for(int x=2;x<126;++x){
                row.m[x]=int16_t(p[x-1]+2*p[x]+p[x+1]);
                row.dx[x]=int16_t(p[x+2]-p[x-2]+2*(p[x+1]-p[x-1]));
            }
        }
        auto& current=t.slices[z%5];
        for(int y=2;y<126;++y){
            const auto* r=t.rows+y;
            for(int x=2;x<126;++x){
                const int i=y*128+x;
                current.m[i]=int16_t(r[-1].m[x]+2*r[0].m[x]+r[1].m[x]);
                current.dx[i]=int16_t(r[-1].dx[x]+2*r[0].dx[x]+r[1].dx[x]);
                current.dy[i]=int16_t(r[2].m[x]-r[-2].m[x]+2*(r[1].m[x]-r[-1].m[x]));
            }
        }
        if(z<4)continue;
        const auto& a=t.slices[(z-4)%5]; const auto& b=t.slices[(z-3)%5];
        const auto& c=t.slices[(z-2)%5]; const auto& d=t.slices[(z-1)%5];
        for(int y=2;y<126;++y){
            Matrix* q=t.a+((z-2)/4*N+y/4)*N;
            for(int x=2;x<126;++x){
                const int i=y*128+x;
                const int gz=current.m[i]-a.m[i]+2*(d.m[i]-b.m[i]);
                const int gy=b.dy[i]+2*c.dy[i]+d.dy[i];
                const int gx=b.dx[i]+2*c.dx[i]+d.dx[i];
                float* m=q[x/4].c;
                m[0]+=float(gz*gz); m[1]+=float(gz*gy); m[2]+=float(gz*gx);
                m[3]+=float(gy*gy); m[4]+=float(gy*gx); m[5]+=float(gx*gx);
            }
        }
    }
    for (auto& m:t.a) for(float& x:m.c) x*=1.f/(64*64*64);
}

struct Coord{int i;float l,h;};
inline Coord coord(float w) noexcept {
    const float p=(w+62.f)*.25f;
    if(p<=0.f)return {0,1.f,0.f};
    if(p>=31.f)return {30,0.f,1.f};
    const int i=int(p);
    return {i,float(i+1)-p,p-float(i)};
}
inline float axis_map(const Frame& f,float w,float u,float v,int axis) noexcept {
    return w*f.n[axis]+u*f.u[axis]+v*f.v[axis];
}
inline void reorient(const Frame& f,Work& t) noexcept {
    for(int w=0;w<N;++w)for(int u=0;u<N;++u)for(int v=0;v<N;++v){
        const float h=float(4*w-62),a=float(4*u-62),b=float(4*v-62);
        const Coord z=coord(axis_map(f,h,a,b,0));
        const Coord y=coord(axis_map(f,h,a,b,1));
        const Coord x=coord(axis_map(f,h,a,b,2));
        const Matrix *m=t.a+(z.i*N+y.i)*N+x.i;
        auto& out=t.b[(w*N+u)*N+v];
        for(int k=0;k<6;++k){
            const float m0=m[0].c[k]*x.l+m[1].c[k]*x.h;
            const float m1=m[N].c[k]*x.l+m[N+1].c[k]*x.h;
            const float m2=m[NN].c[k]*x.l+m[NN+1].c[k]*x.h;
            const float m3=m[NN+N].c[k]*x.l+m[NN+N+1].c[k]*x.h;
            out.c[k]=(m0*y.l+m1*y.h)*z.l+(m2*y.l+m3*y.h)*z.h;
        }
    }
}
inline void smooth(const Matrix* src,Matrix* dst,int stride) noexcept {
    for(int i=0;i<V;++i){
        const int col=(i/stride)%N;
        const Matrix& l=src[col?i-stride:i];
        const Matrix& r=src[col+1<N?i+stride:i];
        for(int k=0;k<6;++k){
            dst[i].c[k]=(col==0||col==N-1)
                ?(l.c[k]+r.c[k])*.5f
                :(l.c[k]+src[i].c[k]+r.c[k])*(1.f/3);
        }
    }
}
inline float dot(const float* a,const float* b) noexcept {
    return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
}
inline float clamp(float a,float l,float h) noexcept {
    return a<l?l:(a>h?h:a);
}
inline void slopes(const Frame& f,Work& t) noexcept {
    // Two separable 3x3x3 averages with valid counts on all six faces.
    for(int i=0;i<6;++i) {
        const int stride=i%3==0?NN:(i%3==1?N:1);
        if(i%2)smooth(t.a,t.b,stride); else smooth(t.b,t.a,stride);
    }
    for(int i=0;i<V;++i){
        const float* m=t.b[i].c;
        float g[3]={m[0]*f.n[0]+m[1]*f.n[1]+m[2]*f.n[2],
                    m[1]*f.n[0]+m[3]*f.n[1]+m[4]*f.n[2],
                    m[2]*f.n[0]+m[4]*f.n[1]+m[5]*f.n[2]};
        const float den=dot(g,f.n);
        const float strength=1.5f*den-.5f*(m[0]+m[3]+m[5]);
        const float gain=clamp((strength/(den+1.f)-.15f)*3.f,0.f,1.f);
        const float scale=-gain/(strength>10.f?strength:10.f);
        const float a=dot(g,f.u)*scale,b=dot(g,f.v)*scale;
        const float length=sqrtf(a*a+b*b);
        const float r=length>.65f?.65f/length:1.f;
        t.a[i].c[0]=a*r;t.a[i].c[1]=b*r;
        t.rhs[i]=0.;
    }
    for(int axis=0;axis<2;++axis){
        const int step=axis?1:N;
        for(int i=0;i<V;++i)if((i/step)%N<N-1){
            const double q=2.*(t.a[i].c[axis]+t.a[i+step].c[axis]);
            t.rhs[i]-=q;t.rhs[i+step]+=q;
        }
    }
}

// DCT-II diagonalizes the path Laplacian D^T D with free boundaries.
// Each sweep uses contiguous blocks of 32 for the transformed axis.
inline void transform(const double* src,double* dst,const double* matrix,int stride) noexcept {
    for(int k=0;k<V;k+=N*stride)for(int s=0;s<stride;++s){
        double row[N]{};
        for(int j=0;j<N;++j){
            const double x=src[k+s+j*stride];
            for(int h=0;h<N;++h)row[h]+=x*matrix[j*N+h];
        }
        for(int h=0;h<N;++h)dst[k+s+h*stride]=row[h];
    }
}
inline void solve(Work& t) noexcept {
    constexpr double pi=3.14159265358979323846;
    for(int j=0;j<N;++j){
        const double a=pi*j/N;
        t.eigen[j]=2.-2.*cos(a);
        for(int i=0;i<N;++i)t.basis[i*N+j]=sqrt((j?2.:1.)/N)*cos((i+.5)*a);
    }
    transform(t.rhs,t.swap,t.basis,NN);
    transform(t.swap,t.rhs,t.basis,N);
    transform(t.rhs,t.swap,t.basis,1);
    for(int i=0;i<V;++i){
        t.swap[i]/=.08*t.eigen[i/NN]+t.eigen[(i/N)%N]+t.eigen[i%N]+.002;
    }
    for(int i=0;i<N;++i)for(int j=0;j<i;++j){
        const double tmp=t.basis[i*N+j];
        t.basis[i*N+j]=t.basis[j*N+i];t.basis[j*N+i]=tmp;
    }
    transform(t.swap,t.rhs,t.basis,NN);
    transform(t.rhs,t.swap,t.basis,N);
    transform(t.swap,t.rhs,t.basis,1);
    for(int i=0;i<V;++i)t.surface[i]=float(t.rhs[i])*.65f;
}

inline float reflected(float w) noexcept {
    // The deformation can extend beyond a single reflection.
    float p=fabsf(w);
    if(p>=254.f)p=fmodf(p,254.f);
    return p>127.f?254.f-p:p;
}
inline double sample_view(const uint8_t* src,const Frame& f,Work& t,double* stats=nullptr) noexcept {
    double sum=0.;
    // The two in-plane coordinates are constant during the four updates
    // of the inverse map. Interpolate them just once per column.
    for(int j=0;j<96;++j)for(int k=0;k<96;++k){
        const float u=float(j)-47.5f,v=float(k)-47.5f;
        const auto y=coord(u),x=coord(v);
        float s[N];
        for(int z=0;z<N;++z){
            const float* p=t.surface+(z*N+y.i)*N+x.i;
            s[z]=y.l*(x.l*p[0]+x.h*p[1])+y.h*(x.l*p[N]+x.h*p[N+1]);
        }
        for(int i=0;i<129;++i){
            const float w=float(i-64);
            float z=w;
            for(int r=0;r<4;++r){
                const auto a=coord(z);
                z=w+(a.l*s[a.i]+a.h*s[a.i+1]);
            }
            const float value=rigid::detail::sample(src,
                reflected(axis_map(f,z,u,v,0)+63.5f),
                reflected(axis_map(f,z,u,v,1)+63.5f),
                reflected(axis_map(f,z,u,v,2)+63.5f));
            t.view[(i*96+j)*96+k]=value;
            sum+=value;
        }
    }
    return rigid::detail::statistic(t.view,sum,stats);
}
} // namespace detail
using rigid::Status;
using rigid::Result;
using rigid::cube_bytes;
inline Status estimate(const uint8_t* data,size_t count,Result& output,edge::Result* extra=nullptr) noexcept {
    if(!data||count!=cube_bytes)return Status::bad_input;
    size_t i=1;
    while(i<count&&data[i]==data[0])++i;
    if(i==count)return Status::uniform;
    double m[3][3];
    rigid::detail::tensor(data,m);
    const auto f=rigid::detail::frame(m);
    auto* a=new detail::Work;
    if(!a)return Status::allocation_failed;
    detail::local_tensors(data,*a);
    detail::reorient(f,*a);
    detail::slopes(f,*a);
    detail::solve(*a);
    double stats[2];
    const double s=detail::sample_view(data,f,*a,extra?stats:nullptr);
    if(extra) *extra=edge::evaluate(a->view,stats[0],stats[1],s,f.n[0]);
    delete a;
    double norm=0.;
    for(float x:f.n)norm+=double(x)*x;
    const double r=(s<0.?-1.:1.)/sqrt(norm);
    for(int j=0;j<3;++j)output.normal_zyx[j]=r*f.n[j];
    output.score=s;
    output.ambiguous=fabs(s)<.003;
    return Status::ok;
}
} // namespace curved
#endif

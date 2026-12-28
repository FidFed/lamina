#pragma once
// Clang emits native WASM operations. Zig's compiler runtime supplies cos
// and fmodf at link time. No host functions are imported by the binary.
inline float sqrtf(float v) noexcept {return __builtin_sqrtf(v);}
inline double sqrt(double v) noexcept {return __builtin_sqrt(v);}
inline float fabsf(float v) noexcept {return __builtin_fabsf(v);}
inline double fabs(double v) noexcept {return __builtin_fabs(v);}
inline double copysign(double v,double sign) noexcept {return __builtin_copysign(v,sign);}
extern "C" {
double cos(double x) noexcept;
float fmodf(float x,float y) noexcept;
}

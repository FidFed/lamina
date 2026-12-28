// Freestanding ABI for the unmodified C++17 curved estimator.
// Every WASM instance is independent. Calls within one instance are serial.
#include "curved.hpp"

namespace {
using Work=curved::detail::Work;
struct Buffers {
    alignas(16) uint8_t input[curved::cube_bytes];
    double output[5];
    alignas(Work) unsigned char storage[sizeof(Work)];
};
Buffers buffers;
bool busy;
static_assert(sizeof(double)==8 && sizeof(float)==4);
static_assert(sizeof(Buffers)<10u*1024*1024);
static_assert(int(curved::Status::ok)==0 && int(curved::Status::uniform)==2);
}

// The bridge owns a single aligned region the exact size of the Work object.
extern "C" void* malloc(size_t bytes) noexcept {
    if (busy || bytes!=sizeof(Work)) return nullptr;
    busy=true;
    return buffers.storage;
}
extern "C" void free(void* p) noexcept {
    if (p==buffers.storage) busy=false;
}

#define EXPORT(name) extern "C" __attribute__((export_name(#name)))
EXPORT(input) uint8_t* input() noexcept {return buffers.input;}
EXPORT(output) double* output() noexcept {return buffers.output;}
EXPORT(size) size_t size() noexcept {return sizeof(buffers);}
EXPORT(run) int run() noexcept {
    curved::Result r{};
    const auto status=curved::estimate(buffers.input,curved::cube_bytes,r);
    if(status==curved::Status::ok) {
        for(int i=0;i<3;++i) buffers.output[i]=r.normal_zyx[i];
        buffers.output[3]=r.score;
        buffers.output[4]=r.ambiguous ? 1.0 : 0.0;
    }
    return int(status);
}

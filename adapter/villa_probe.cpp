// Standalone CPU comparison against the upstream, unmodified vc_reader code.
// Build with C++20 and -I/path/to/villa/vc_reader/src/cpp.
#include <sheet_normal/normal.hpp>
#include <array>
#include <charconv>
#include <cstdio>
#include <cstring>
#include <vector>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif

namespace sn = vcr::sheet_normal;

int main(int argc, char** argv) {
    if (argc != 4) {
        std::fputs("Usage: villa_probe ORIGIN_Z ORIGIN_Y ORIGIN_X < cube.u8\n", stderr);
        return 2;
    }
    constexpr int n = 128, w = sn::width;
    static_assert(w == 109);
    std::int64_t origin[3], shape[3], start[3];
    double xyz[3];
    for (int i = 0; i < 3; ++i) {
        const char* first = argv[i+1];
        const char* last = first + std::strlen(first);
        auto [end, ec] = std::from_chars(first, last, origin[i]);
        if (ec != std::errc{} || end != last || origin[i] < 0 ||
            origin[i] >= (std::int64_t(1) << 51)) {
            std::fputs("Expected nonnegative integer voxel origins in ZYX order.\n", stderr);
            return 2;
        }
        shape[i] = origin[i]+n;
        xyz[2-i] = double(origin[i])+63.5;
    }
    bool valid = false;
    float offsets[3], center[4], out[4];
    sn::region(xyz, shape, start, offsets, &valid);
    sn::center(offsets, valid, center);
    for (int i = 0; i < 3; ++i) {
        start[i] -= origin[i];
        if (!valid || start[i] < 0 || start[i]+w > n) return 3;
    }
#ifdef _WIN32
    if (_setmode(_fileno(stdin), _O_BINARY) == -1) return 4;
#endif
    std::vector<std::uint8_t> volume(n*n*n), patch(w*w*w);
    if (std::fread(volume.data(), 1, volume.size(), stdin) != volume.size() ||
        std::fgetc(stdin) != EOF || std::ferror(stdin)) {
        std::fputs("Expected exactly 128 cubed uint8 voxels in C-order ZYX.\n", stderr);
        return 2;
    }
    for (int z = 0; z < w; ++z) for (int y = 0; y < w; ++y) {
        const auto src = ((z+start[0])*n + y+start[1])*n + start[2];
        std::memcpy(patch.data()+(z*w+y)*w, volume.data()+src, w);
    }
    sn::cpu(patch.data(), center, out, 1);
    std::printf("{\"normal_xyz_gap\":[%.9g,%.9g,%.9g,%.9g],"
                "\"local_start_zyx\":[%d,%d,%d],"
                "\"offsets_xyz\":[%.9g,%.9g,%.9g],\"recipe\":\"%s\"}\n",
                out[0], out[1], out[2], out[3], int(start[0]), int(start[1]), int(start[2]),
                offsets[0], offsets[1], offsets[2], sn::recipe);
    return std::ferror(stdout) ? 5 : 0;
}

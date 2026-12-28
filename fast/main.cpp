#ifdef LAMINA_FLAT
#include "rigid.hpp"
namespace model=rigid;
#else
#include "curved.hpp"
namespace model=curved;
#endif
#include <stdio.h>
#ifdef _WIN32
#include <io.h>
#include <fcntl.h>
#endif

int main(int argc, char**) {
    if (argc!=1) {
        fputs("Usage: lamina < cube.u8\n", stderr);
        return 2;
    }
#ifdef _WIN32
    if (_setmode(_fileno(stdin), _O_BINARY)==-1) {
        fputs("Could not set standard input to binary mode.\n", stderr);
        return 2;
    }
#endif
    auto* data=static_cast<uint8_t*>(malloc(rigid::cube_bytes));
    if (!data) return 4;
    if (fread(data,1,rigid::cube_bytes,stdin)!=rigid::cube_bytes ||
        fgetc(stdin)!=EOF || ferror(stdin)) {
        free(data);
        fputs("Expected exactly 2097152 bytes of uint8 ZYX data.\n",stderr);
        return 2;
    }
    rigid::Result r{};
    const auto status=model::estimate(data,rigid::cube_bytes,r);
    free(data);
    if (status==rigid::Status::uniform) {
        fputs("Uniform cube has no identifiable direction.\n",stderr);
        return 3;
    }
    if (status!=rigid::Status::ok) {
        fputs("Could not process cube.\n",stderr);
        return 4;
    }
    printf("{\"normal_zyx\":[%.17g,%.17g,%.17g],\"score\":%.17g,\"ambiguous\":%s}\n",
           r.normal_zyx[0],r.normal_zyx[1],r.normal_zyx[2],r.score,r.ambiguous?"true":"false");
    return ferror(stdout) ? 5 : 0;
}

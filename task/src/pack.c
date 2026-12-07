#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "bytes.h"
uint32_t crc32_buf(const uint8_t *buf, size_t len);

int main(int argc, char **argv) {
    if (argc != 3) { fprintf(stderr, "usage: pack in.csv out.tlm\n"); return 2; }
    FILE *in = fopen(argv[1], "r"); if (!in) { perror("input"); return 2; }
    unsigned id[4096]; unsigned long long ts[4096]; unsigned val[4096]; unsigned fl[4096];
    size_t n = 0; char line[256];
    while (fgets(line, sizeof line, in)) {
        if (line[0] == '#' || line[0] == '\n') continue;
        if (sscanf(line, "%u,%llu,%u,%u", &id[n], &ts[n], &val[n], &fl[n]) != 4) return 2;
        if (++n >= 4096) break;
    }
    fclose(in);
    const size_t RS = 16;
    uint8_t *block = calloc(n, RS);
    for (size_t i = 0; i < n; i++) {
        uint8_t *p = block + i * RS;
        w16be(p + 0, (uint16_t)id[i]);
        w64be(p + 2, (uint64_t)(ts[i] / 1000));
        w32le(p + 10, (uint32_t)val[i]);
        p[14] = (uint8_t)fl[i];
        p[15] = 0;
    }
    uint32_t crc = crc32_buf(block, n * RS);
    FILE *out = fopen(argv[2], "wb"); if (!out) return 2;
    fwrite("TLM2", 1, 4, out);
    uint8_t hdr[3]; hdr[0] = 2; w16be(hdr + 1, (uint16_t)n);
    fwrite(hdr, 1, 3, out);
    fwrite(block, RS, n, out);
    uint8_t tail[4]; w32be(tail, crc); fwrite(tail, 1, 4, out);
    fclose(out);
    fprintf(stderr, "stage=pack records=%zu bytes=%zu\n", n, 11 + n * RS);
    return 0;
}

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "bytes.h"
uint32_t crc32_buf(const uint8_t *buf, size_t len);

int main(int argc, char **argv) {
    if (argc != 3) { fprintf(stderr, "usage: unpack in.tlm out.csv\n"); return 2; }
    FILE *in = fopen(argv[1], "rb"); if (!in) { perror("input"); return 2; }
    fseek(in, 0, SEEK_END); long size = ftell(in); fseek(in, 0, SEEK_SET);
    uint8_t *d = malloc((size_t)size);
    if (!d || fread(d, 1, (size_t)size, in) != (size_t)size) return 2;
    fclose(in);
    if (size < 15 || memcmp(d, "TLM2", 4) != 0) { fprintf(stderr, "bad magic\n"); return 2; }
    if (d[4] != 2) { fprintf(stderr, "bad version\n"); return 2; }
    uint32_t count = r16be(d + 5);
    const size_t RS = 16;
    if ((long)(11 + count * RS) != size) { fprintf(stderr, "size mismatch\n"); return 2; }
    uint8_t *block = d + 7;
    uint32_t crc = crc32_buf(block, count * RS);
    if (crc != r32be(d + size - 4)) { fprintf(stderr, "crc mismatch\n"); return 3; }
    FILE *out = fopen(argv[2], "w"); if (!out) return 2;
    for (uint32_t i = 0; i < count; i++) {
        uint8_t *p = block + i * RS;
        fprintf(out, "%u,%llu,%u,%u\n", (unsigned)r16be(p), (unsigned long long)r64be(p + 2), (unsigned)r32be(p + 10), p[14]);
    }
    fclose(out);
    return 0;
}

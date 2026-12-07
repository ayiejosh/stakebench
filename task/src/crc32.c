#include <stdint.h>
#include <stddef.h>
static uint32_t table[256]; static int ready = 0;
static void init(void){for(uint32_t i=0;i<256;i++){uint32_t c=i;for(int k=0;k<8;k++)c=(c&1)?0xEDB88320u^(c>>1):c>>1;table[i]=c;}ready=1;}
uint32_t crc32_buf(const uint8_t*b,size_t n){if(!ready)init();uint32_t c=0xFFFFFFFFu;for(size_t i=0;i<n;i++)c=table[(c^b[i])&0xFF]^(c>>8);return c^0xFFFFFFFFu;}

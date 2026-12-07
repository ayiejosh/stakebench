CC ?= cc
CFLAGS ?= -O2 -Wall -Isrc
all: build/pack build/unpack
build/crc32.o: src/crc32.c
	@mkdir -p build
	$(CC) $(CFLAGS) -c $< -o $@
build/pack: src/pack.c build/crc32.o
	@mkdir -p build
	$(CC) $(CFLAGS) src/pack.c build/crc32.o -o $@
build/unpack: src/unpack.c build/crc32.o
	@mkdir -p build
	$(CC) $(CFLAGS) src/unpack.c build/crc32.o -o $@
clean:
	rm -f build/*.o build/pack build/unpack
.PHONY: all clean

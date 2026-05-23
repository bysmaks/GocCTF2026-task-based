#!/bin/sh
gcc -g3 -O0 -o chall -fPIE -fstack-protector chall.c -Wl,-z,relro,-z,now

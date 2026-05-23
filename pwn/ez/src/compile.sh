#!/bin/sh
gcc -O0 -o chall -fPIE -fstack-protector chall.c -Wl,-z,relro,-z,now

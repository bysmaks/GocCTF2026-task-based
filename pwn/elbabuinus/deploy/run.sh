#!/bin/sh

cd /app
./qemu -L ./fs -plugin file=./filter.so ./chall

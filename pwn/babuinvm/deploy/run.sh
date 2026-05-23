#!/bin/sh
socat tcp-listen:6702,reuseaddr,fork exec:"./chall"

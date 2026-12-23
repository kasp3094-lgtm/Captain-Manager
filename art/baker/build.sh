#!/bin/sh
# Compiles the light baker. Needs a C++17 compiler and Embree 4 (Ubuntu: libembree-dev).
set -e
cd "$(dirname "$0")"
out="${ART_BIN:-/home/user/art-env/bin}"
mkdir -p "$out"
g++ -O3 -march=native -ffast-math -std=c++17 -Wall -o "$out/baker" baker.cpp -lembree4 -lpthread

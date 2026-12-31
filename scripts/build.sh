#!/bin/sh
# Build the playable site into dist/. Serve that folder over HTTP to play.
set -eu
cd "$(dirname "$0")/.."
rm -rf dist
mkdir -p dist
cp -R web/. dist/
blood build web.root --target wasm32-unknown-unknown --emit cdylib -o dist/evensong/game.wasm
blood build warweb.root --target wasm32-unknown-unknown --emit cdylib -o dist/gravetide/war.wasm

#!/bin/sh
# the whole way on four pictures of a body whose proportions are known (own renders of the MakeHuman body, CC0), a minute and a half
cd "$(dirname "$0")/.." || exit 1
out=${1:-../../build/photofit/example}; mkdir -p "$out"
python fit.py example/refs.json example/marks.json -o "$out/fit.json"
python model.py proof/man.json -o "$out/model.json" > /dev/null
python table.py "$out/fit.json" "$out/model.json" -o "$out/table.md"
python overlay.py example/refs.json example/marks.json "$out/fit.json" proof/man.json "$out/overlay"
echo; echo "and against the truth, which nobody has in real life:"
python proof/secret.py score "$out/fit.json" example/truth.json

#!/bin/zsh
# one config per stdin line, run side by side
cd ${0:a:h}/..; n=0
while read -r o; do n=$((n+1)); TH=2 .venv/bin/python build/${TR:-train2}.py --epochs 400 --secs ${S:-40} --out /tmp/m$n.json ${=o} 2>&1 | grep -E "END|Error" |  sed "s/.*json', //" & done; wait

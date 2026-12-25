#!/bin/bash
while true; do
    python3 bots_circulares_mortais.py -10 -vel 0.5 &
    PID=$!
    sleep 13
    kill $PID 2>/dev/null
    wait $PID 2>/dev/null
done

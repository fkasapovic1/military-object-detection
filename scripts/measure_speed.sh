#!/bin/sh
# Starts three rounds of the live speed test on the connected phone. The rounds run on the phone
# itself, so the cable may be unplugged. The order changes so that heat affects all variants alike.
# Usage: scripts/measure_speed.sh start | fetch   (set ANDROID_SERIAL if more devices are connected)
set -e
CHECK=/sdcard/Android/data/ba.unsa.etf.detection/files/check
RUNNER=ba.unsa.etf.detection.test/androidx.test.runner.AndroidJUnitRunner
case "$1" in
start)
    round() {
        printf 'am instrument -w -e class ba.unsa.etf.detection.SpeedTest -e round %s -e variants %s %s; ' "$1" "$2" "$RUNNER"
    }
    F512=best_512_fp32 I512=best_512_int8 F640=best_640_fp32 F416=best_416_fp32
    rounds=$(
        round 1 $F512:track,$F512:plain,$I512:track,$I512:plain,$F640:track,$F416:track
        round 2 $F416:track,$F640:track,$I512:plain,$I512:track,$F512:plain,$F512:track
        round 3 $I512:track,$F512:track,$F416:track,$F512:plain,$F640:track,$I512:plain
    )
    adb shell "rm -f $CHECK/speed_[123].json; nohup sh -c '$rounds' > /data/local/tmp/speed.log 2>&1 &"
    echo "Started. It takes about five minutes; do not touch the phone."
    ;;
fetch)
    cd "$(dirname "$0")/.."
    for i in 1 2 3; do adb pull "$CHECK/speed_$i.json" runs/android_check/; done
    ;;
*)
    sed -n 2,4p "$0"
    exit 1
    ;;
esac

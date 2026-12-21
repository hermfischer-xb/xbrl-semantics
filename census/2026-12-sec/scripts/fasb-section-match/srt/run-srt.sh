#!/bin/bash
# SRT runs of ../smScanSrt.py over the full feed, 6 shards, each needing up to about 3 GiB of memory, resumable via out-<V>/done-N.txt.
#   run-srt.sh S0   -> out-S0/  (srt-aware key, FASB networks only)
#   run-srt.sh S1   -> out-S1/  (srt-aware key, FASB + SRT networks)
cd "$(dirname "$0")"
V=$1
case $V in
  S0) export NETFILE=$(cd .. && pwd)/fasb-networks-2026.json ;;
  S1) export NETFILE=$PWD/fasb-srt-networks-2026.json ;;
  *) echo "usage: $0 S0|S1"; exit 2 ;;
esac
FEED=${FEED:?set FEED to the feed index written by common/feeds/sec/feedBuild.py}
N=6
JOBS=()
for ((i=0; i<N; i++)); do
  python3 -I ../smScanSrt.py "$FEED" out-$V $i $N &
  JOBS+=($!)
done
wait "${JOBS[@]}"
echo "all shards finished $V $(date)"

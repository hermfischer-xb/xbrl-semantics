#!/bin/bash
# Full custom-concept census: 6 shards, each needs up to about 3 GiB of memory, resumable via out/done-N.txt.
cd "$(dirname "$0")"
FEED=${FEED:?set FEED to the feed index written by common/feeds/sec/feedBuild.py}
N=6
JOBS=()
for ((i=0; i<N; i++)); do
  python3 -I ccScan.py "$FEED" out $i $N &
  JOBS+=($!)
done
wait "${JOBS[@]}"
echo "all shards finished $(date)"

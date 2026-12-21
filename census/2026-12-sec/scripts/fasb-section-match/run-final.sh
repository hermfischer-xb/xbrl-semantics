#!/bin/bash
# FINAL rerun (smScanFinal.py: A, B, C with broader suffixes, deterministic ties, us-gaap-only title route, c4p): 6 shards, each needs up to about 3 GiB of memory, resumable via out-final/done-N.txt.
cd "$(dirname "$0")"
FEED=${FEED:?set FEED to the feed index written by common/feeds/sec/feedBuild.py}
N=6
JOBS=()
for ((i=0; i<N; i++)); do
  python3 -I smScanFinal.py "$FEED" out-final $i $N &
  JOBS+=($!)
done
wait "${JOBS[@]}"
echo "all shards finished $(date)"

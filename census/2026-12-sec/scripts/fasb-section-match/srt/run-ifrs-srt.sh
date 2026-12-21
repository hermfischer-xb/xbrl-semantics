#!/bin/bash
# IFRS + SRT run: ../smScanIfrsSrt.py over the IFRS subset feed with the v2 learned mapping and IFRS 2025 + 46 SRT networks.
cd "$(dirname "$0")"
export NETFILE=$PWD/ifrs-srt-networks.json
export IFRS_EXTRA_TB=$(cd .. && pwd)/ifrs/v2/learned-map.json
N=3
JOBS=()
for ((i=0; i<N; i++)); do
  python3 -I ../smScanIfrsSrt.py ../ifrs/feed-ifrs.tsv out-ifrs-srt $i $N &
  JOBS+=($!)
done
wait "${JOBS[@]}"
echo "all shards finished ifrs-srt $(date)"

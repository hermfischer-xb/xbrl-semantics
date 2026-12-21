#!/bin/bash
# IFRS section-match run: smScanIfrs.py over the IFRS-basis subset feed (from per-filing-final.csv), 3 shards (up to about 3 GiB of memory each),
# resumable via out-ifrs/done-N.txt.
cd "$(dirname "$0")"
FEED=feed-ifrs.tsv
N=3
JOBS=()
for ((i=0; i<N; i++)); do
  python3 -I ../smScanIfrs.py "$FEED" out-ifrs $i $N &
  JOBS+=($!)
done
wait "${JOBS[@]}"
echo "all shards finished $(date)"

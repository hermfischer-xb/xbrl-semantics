#!/bin/bash
# ifrs-v2 runs of ../../smScanIfrsV2.py over the IFRS subset feed, 3 shards (up to about 3 GiB of memory each).
#   run-v2.sh dump      -> out-dump/   (no extra mapping, every section dumped: learning input + v1 reproduction)
#   run-v2.sh learned   -> out-learned/ (IFRS_EXTRA_TB=learned-map.json, every section dumped)
cd "$(dirname "$0")"
MODE=$1
case $MODE in
  dump) OUT=out-dump; unset IFRS_EXTRA_TB ;;
  learned) OUT=out-learned; export IFRS_EXTRA_TB=$PWD/learned-map.json ;;
  *) echo "usage: $0 dump|learned"; exit 2 ;;
esac
export DUMP_ALL=1
N=3
JOBS=()
for ((i=0; i<N; i++)); do
  python3 -I ../../smScanIfrsV2.py ../feed-ifrs.tsv $OUT $i $N &
  JOBS+=($!)
done
wait "${JOBS[@]}"
echo "all shards finished $MODE $(date)"

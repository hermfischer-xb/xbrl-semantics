#!/bin/bash
# Build the standard-section concept lists and FASB meta lists from taxonomy packages you have downloaded.
# The outputs are derived from FASB and IFRS Foundation material and are not distributed with this
# repository (see SOURCES.md); build them locally for your own use.
#
#   build.sh <us-gaap-2026 dir> <srt-2026 dir> [<IFRSAT-2025/full_ifrs dir>]
#
# Writes generated/ next to this script:
#   fasb-networks-2026.json  srt-networks-2026.json  fasb-srt-networks-2026.json
#   fasb-meta-2026/{trait,classSubclass,dimEquiv}.txt
#   and, with the IFRS folder: ifrs-networks-2025.json  ifrs-srt-networks.json  catalog-textblocks-2025.json
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
USGAAP=${1:?usage: build.sh <us-gaap-2026 dir> <srt-2026 dir> [<IFRSAT-2025/full_ifrs dir>]}
SRT=${2:?usage: build.sh <us-gaap-2026 dir> <srt-2026 dir> [<IFRSAT-2025/full_ifrs dir>]}
IFRS=$3
OUT="$HERE/generated"
mkdir -p "$OUT"
python3 -I "$HERE/fasb/buildFasbStyleNetworks.py" us-gaap "$USGAAP" "$OUT/fasb-networks-2026.json"
python3 -I "$HERE/fasb/buildFasbStyleNetworks.py" srt "$SRT" "$OUT/srt-networks-2026.json"
python3 -I "$HERE/fasb/buildFasbMetaLists.py" "$USGAAP" "$OUT/fasb-meta-2026"
concat() { python3 -I -c 'import json,sys; json.dump(json.load(open(sys.argv[1]))+json.load(open(sys.argv[2])), open(sys.argv[3],"w"), indent=0)' "$@"; }
concat "$OUT/fasb-networks-2026.json" "$OUT/srt-networks-2026.json" "$OUT/fasb-srt-networks-2026.json"
if [ -n "$IFRS" ]; then
  python3 -I "$HERE/ifrs/buildIfrsNetworks.py" "$IFRS" "$OUT/ifrs-networks-2025.json"
  python3 -I "$HERE/ifrs/buildIfrsCatalogCandidates.py" "$OUT/ifrs-networks-2025.json" "$OUT/catalog-textblocks-2025.json"
  concat "$OUT/ifrs-networks-2025.json" "$OUT/srt-networks-2026.json" "$OUT/ifrs-srt-networks.json"
fi
echo "written to $OUT"

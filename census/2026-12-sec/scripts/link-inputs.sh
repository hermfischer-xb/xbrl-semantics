#!/bin/bash
# Link the locally built standard-section files (common/standard-sections/build.sh) into the
# places the census scripts read them from. The links are ignored by git.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
G="$(cd "$HERE/../../../common/standard-sections/generated" && pwd)"
link() { [ -e "$G/$1" ] && ln -sfn "$G/$1" "$HERE/$2" && echo "$2 -> $G/$1" || echo "missing $G/$1 (skipped)"; }
link fasb-meta-2026             custom-concept-census/fasb-meta-2026
link fasb-networks-2026.json    fasb-section-match/fasb-networks-2026.json
link ifrs-networks-2025.json    fasb-section-match/ifrs/ifrs-networks-2025.json
link catalog-textblocks-2025.json fasb-section-match/ifrs/catalog-textblocks-2025.json
link srt-networks-2026.json     fasb-section-match/srt/srt-networks-2026.json
link fasb-srt-networks-2026.json fasb-section-match/srt/fasb-srt-networks-2026.json
link ifrs-srt-networks.json     fasb-section-match/srt/ifrs-srt-networks.json

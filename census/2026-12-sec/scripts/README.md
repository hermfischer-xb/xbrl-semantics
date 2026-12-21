# Rerunning the 2026-12 census

Python 3.9+ and lxml (`pip install lxml`). Paths below are relative to the repository root.

## 1. Standard sections and FASB meta lists (built locally)

Download and unpack the taxonomies listed in [SOURCES.md](../../../SOURCES.md), then:

```
common/standard-sections/build.sh <us-gaap-2026 dir> <srt-2026 dir> <IFRSAT-2025/full_ifrs dir>
census/2026-12-sec/scripts/link-inputs.sh
```

The first writes `common/standard-sections/generated/`; the second links those files into the folders
the census scripts read them from. Both outputs are ignored by git. The builders reproduce the files
the census used byte for byte (checked 2026-12-21).

## 2. Feed index and filings

```
python3 common/feeds/sec/feedBuild.py feed.tsv 2024-01 2026-10 --cache $XBRL_CACHE --download \
    --user-agent "Your Name you@example.com"
```

This fetches the SEC's monthly XBRL RSS feeds and each filing's XBRL zip into `$XBRL_CACHE`, laid out
by URL path, at under 10 requests a second as the SEC asks of automated clients. It is a long
download (about 380,000 zips); try one month first. Without `--download` it only indexes what is
already in the cache. On two cached months it reproduced the census's feed index row for row.

## 3. Census runs

Settings come from the environment:

| Variable | Used by | Meaning |
|---|---|---|
| `FEED` | `run.sh`, `run-final.sh`, `run-srt.sh` | the feed index from step 2 |
| `XBRL_CACHE` | section-match scanners | a local mirror, in URL layout, of the standard schemas that filings reference (us-gaap, srt, dei, ifrs-full of each year). Running Arelle over a filing with a web cache fills such a mirror; unresolved references are counted in the `unresolved_locs` column. |
| `US_GAAP_2026_DIR` | `ccScan.py` | the unpacked us-gaap-2026 package (default: inside `XBRL_CACHE`) |
| `IFRS_COR_XSD` | IFRS scanners | `full_ifrs-cor_2025-03-27.xsd` from IFRSAT-2025 |

Run order, from `census/2026-12-sec/scripts/`. Each run script shards the feed over parallel
processes, can be resumed, and needs up to about 3 GiB of memory per process:

1. `custom-concept-census/run.sh`, then `python3 ccAggregate.py out` → custom concepts.
2. `fasb-section-match/run-final.sh`, then `python3 smAggregateFinal.py out-final` → section matching, US GAAP.
3. `python3 makeIfrsFeed.py $FEED fasb-section-match/per-filing-final.csv fasb-section-match/ifrs/feed-ifrs.tsv`
4. `fasb-section-match/ifrs/run-ifrs.sh`, then `python3 smAggregateIfrs.py out-ifrs` → IFRS v1.
5. `fasb-section-match/ifrs/v2/run-v2.sh dump`, `python3 learnV2.py out-dump` (writes
   `learned-map.json`), `run-v2.sh learned`, `python3 aggV2.py` → IFRS v2.
6. `fasb-section-match/srt/run-srt.sh S0`, `run-srt.sh S1`, `run-ifrs-srt.sh`, then `python3 aggSrt.py` → SRT pass.

`fasb-section-match/ifrs/v2/learned-map.json` is the map the census learned in step 5; it is kept so
the IFRS v2 and SRT runs can be repeated without relearning. On a 12-filing sample these scripts
reproduced the census rows exactly (checked 2026-12-20).

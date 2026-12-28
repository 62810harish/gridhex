# GridHex ECC and the original ECC

**Use GridHex for a ChatGPT brief or a focused media check. Use the original ECC for a full engineering workflow.** The original project already includes a [Codex configuration](https://github.com/affaan-m/ECC/tree/957202ab354defc87beb1eca755de696de8e5098/.codex) and a [native Codex setup path](https://github.com/affaan-m/ECC/tree/957202ab354defc87beb1eca755de696de8e5098#readme).

## What is included

| Capability | GridHex | Original ECC |
| --- | --- | --- |
| Task guidance | One installed skill with six perspectives for one assistant | 329 primary skill documents and 72 agent definitions in the source tree |
| Commands and rules | Summaries and links for 99 command guides and 122 rule files including the index | Full definitions and guides, with availability depending on the host |
| Execution | Three local scripts for lookup, media inspection and Blender contact checks | Wider automation, hook configuration and platform integrations |
| ChatGPT | One attachable text file, project instructions and a local prompt browser | Source material and supported coding integrations |
| Source access | 622 short records, optional full-text index | Full 5,269-file tree at the compared revision |

## Review score

These are editorial ratings for a reusable toolkit. Both columns use the same five equally weighted criteria. They describe scope and practical use. No model speed or intelligence benchmark was run.

| Criterion | GridHex | Original | Reason |
| --- | ---: | ---: | --- |
| Depth of included source material | 7 | 10 | GridHex keeps the guide index and links. Full text needs an extra download. |
| Automation and integrations | 4 | 10 | GridHex has three task scripts. ECC has broader host integrations and configurable hooks. |
| Starting from an ordinary ChatGPT chat | 9 | 6 | The GridHex one-file handoff takes less setup for this use case. |
| Repeatable checks and test coverage | 7 | 9 | The local fixtures are specific and limited. The original has 693 files under tests, which were inspected by inventory only. |
| Practical guidance and discovery | 8 | 9 | GridHex has an offline prompt browser and useful diagnostics. Short, informal searches still miss guides. ECC supplies full guides and platform documentation. |
| **Total** | **35/50** | **44/50** | **7.0/10 and 8.8/10** |

## Verification

Compared the [catalog source](https://github.com/affaan-m/ECC/tree/3811632ed105eec8e4767e44ac5a667bc7ca6b7d) to [the upstream revision checked](https://github.com/affaan-m/ECC/tree/957202ab354defc87beb1eca755de696de8e5098). All 622 primary source files were byte-identical across these two revisions. Only [control-pane state](https://github.com/affaan-m/ECC/blob/957202ab354defc87beb1eca755de696de8e5098/scripts/lib/control-pane/state.js) and [its test](https://github.com/affaan-m/ECC/blob/957202ab354defc87beb1eca755de696de8e5098/tests/lib/control-pane-state.test.js) changed. This verifies source freshness for the catalog scope. The summaries are shorter than the original guides.

To repeat the inventory check, use the source ZIPs for both commits from GitHub codeload.

```sh
python tools/compare_source.py "path/to/pinned.zip" "path/to/candidate.zip"
```

| Check | Observed result |
| --- | --- |
| Distribution tests | 8 passed, including field parity for all 622 records across the HTML, text and JSON files. The text version intentionally keeps up to three topics per record. |
| Offline browser logic | 6 starters, 4 filters and both prompt formats passed in a simulated document. |
| Targeted lookup examples | All 15 returned the expected first result. Several rely on explicit keyword mappings. |
| Additional query sample | 6 of 12 found a preselected guide in the first three results. See [the exact queries and targets](tests/relevance.py). |
| Optional index | Rebuilt 5,269 paths and 5,217 nonempty text bodies from the verified ZIP. |
| Video | A local 44-second 1080 × 1920 file decoded with audio. The validator rejected wrong aspect and duration. The film is excluded from the distribution. |
| Blender 5.2.1 | Two proxy boxes intersected only on frame 2. The revised motion had zero intersections across the three sampled frames. |

The 12-query sample is small and uses specific target IDs. For example, “fix broken CI” returned a related build-fix guide that was outside the accepted list. “Watermark crop” found nothing. “Review TS code” missed the TypeScript reviewer. The optional full-text search surfaced the PostgreSQL guide for “slow SQL queries”.

**Priority for the next version** — improve short-query matching and compare the revised search on fresh prompts. More tests with real character rigs would make contact-check results more useful. The original ECC runtime and its full test suite were not run.

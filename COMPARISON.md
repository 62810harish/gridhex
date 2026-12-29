# GridHex ECC 4 · Evidence

## V4 checks

In a Windows trial, three live Codex reviewers received sampled frames and measurements from a four-second **SIGNAL 47** test clip. All three identified the title, orange shape, aspect mismatch and blank ending. They shared the measurements, so this tests the review workflow and their interpretation of the evidence. It does not measure independent detection from raw video.

| Trial | Observed result |
| --- | --- |
| Original | 640 × 360, 25 fps, −32.25 LUFS, silence and a freeze from 3.00 seconds with black frames through 3.96 seconds |
| Make copies with trim and leveling enabled | Both 1080 × 1920 and 1920 × 1080 outputs ran for 3 seconds at −15.97 LUFS. Both passed a fresh local check. |
| Blender 5.2 handoff | The new scene reopened with 100 frames, two strips and a combined marker at frame 76, exactly 3.00 seconds into the source. |

[Desktop tests](tests/test_v4.py) exercise project separation, issue history, folder monitoring, source changes, optional fixes and Blender markers. [Run the checks](DESKTOP.md#verification). Online responses are simulated in the repeatable suite. The separate live trial used three account calls.

Desk supports a specific set of local actions. Browser buttons open destinations. Posting, scheduling and unrestricted control of other windows remain outside this release. The trial covers one synthetic clip and does not establish a universal quality score.

## V3 archive

V3 adds a Windows panel, file and project selection, one saved project note, OCR, one-shot dictation, launcher buttons, in-app Blender measurements, local video review and an optional online review dialog. [Desktop setup and limitations](DESKTOP.md)

The V3 test file covers routing, restricted input, project memory, size limits, staged user choices, desktop rendering, video verification, preview privacy, search, separate reviewer errors and Windows OCR. Online calls are simulated. The Windows speech check uses synthetic speech separately from the test suite. The shipped tests do not need private footage.

**What the results mean.** Tests check specific features and failure paths. They do not demonstrate a perfect assistant, unattended desktop control or a performance advantage over the upstream ECC project. The V2 score below is historical. V3 has no independent product rating.

## V2 comparison archive

**GridHex ECC 2 is a local creative toolkit and a ChatGPT workflow library.** The original [ECC](https://github.com/affaan-m/ECC/tree/957202ab354defc87beb1eca755de696de8e5098) is a broader engineering system with native Codex support, hooks and multiple integrations.

## Finding the right guide

A hit means at least one preselected guide ID appeared in the first three results. The same target IDs and prompts were used for both versions. A miss can still include a useful alternative. These are author-selected examples, with no user study or model intelligence benchmark.

| Sample | V1 | V2 after improvements | V2 result on first exposure |
| --- | ---: | ---: | --- |
| [12 original queries](tests/relevance.py) | 6/12 | 12/12 | Known during design |
| [30 additional tasks](tests/tasks.py) | 18/30 | 30/30 | Known during design |
| [20 follow-up queries](tests/followup.py) | 7/20 | 20/20 | 17/20 before adjusting for three misses |
| **Total on these known cases** | **31/62** | **62/62** | **The final sample is a regression suite.** |

The first result was an accepted guide for 55 of the 62 final queries. V2 normalizes common terms, discounts generic words and combines guide names, topic vocabulary, descriptions and heading keywords. The browser and Python tools share the same term weights. The first follow-up run missed camera shake, documentary verification and exception handling. Those concepts were then expanded. The final result cannot predict accuracy on unfamiliar prompts, new languages or another model.

The original set of 15 targeted shortcut checks is separate and includes explicit mappings. The original ECC runtime was not scored on these queries. It does not use the GridHex ranker.

## Same five review criteria

These are editorial judgments about the packaged products. Scores are equally weighted. The original's score is based on a source inspection, without running its installation or complete suite.

| Criterion | GridHex V1 | GridHex V2 | ECC | Basis |
| --- | ---: | ---: | ---: | --- |
| Depth of source material | 7 | 8 | 10 | Added keyword coverage across primary guides. Complete source bodies still need the optional index or GitHub. |
| Automation and integrations | 4 | 7 | 10 | Added a batch report, grip and foot tracking, a staged Git review, preflight and a test runner. Upstream has wider integration and lifecycle support. |
| Starting from an ordinary ChatGPT chat | 9 | 9 | 6 | Single-file guidance, symptom examples, prompt generation and project instructions. Local execution depends on tool access. |
| Repeatable checks and coverage | 7 | 9 | 9 | Media failures, a staged-index fixture, a moving prop test, the search suite and UI logic now have runnable checks. |
| Practical guidance and discovery | 8 | 9 | 9 | Explanations and searchable topics improve discovery. Some tasks still need the second or third result. |
| **Total** | **35/50** | **42/50** | **44/50** | **7.0, 8.4 and 8.8 out of 10** |

## What ran

- 18 Python tests passed with Git, FFmpeg and FFprobe. Tests include malformed media, a wrong aspect ratio, silent required audio, a freeze, a black interval, invalid code, input preservation and refusal to overwrite a report.
- A Node.js simulated document tested the six starter buttons, four filters, prompt copying, the updated ranking and the empty-results state. This does not check every browser or display size.
- Blender 5.2.1 detected an intersection on frame 2 in a proxy scene. A separate moving card test found 0.08 scene units of relative grip drift on frame 2. Neither warning remained after the fixture was corrected. A six-frame real scene sample was also checked. Its file digest was unchanged. These samples establish basic operation only.
- Two private vertical exports decoded. One produced four quiet intervals for review. Neither file nor its report is included in the repository.
- The offline index contains 5,269 paths and 5,217 nonempty text bodies. All 622 primary guide files were identical between [the pinned source](https://github.com/affaan-m/ECC/tree/3811632ed105eec8e4767e44ac5a667bc7ca6b7d) and [the compared source](https://github.com/affaan-m/ECC/tree/957202ab354defc87beb1eca755de696de8e5098). Only the control pane state script and its test differed.

## Reproduce the checks

Use [the V1 source](https://github.com/62810harish/gridhex/tree/2d4ddb1f78fd7e30614dd10c0207eb8794bc1740) as a separate checkout when comparing releases. Run the following at the root of V2.

```sh
python tests/relevance.py
python tests/tasks.py --brief
python tests/followup.py --brief
python tests/tasks.py --root "path/to/v1" --brief
python tests/followup.py --root "path/to/v1" --brief
python tools/compare_source.py "path/to/pinned.zip" "path/to/candidate.zip"
```

To regenerate the lightweight keyword data, use `python tools/build_sections.py "path/to/pinned.zip"` followed by `python tools/sync_library.py`. The section builder checks the original ZIP digest and collects heading terms. It does not execute the archive contents.

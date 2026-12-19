---
title: Performance and correctness
section: ENGINEERING
---
# Evidence for a release

A faster wrong answer fails the build. The compiler and programs it produces have separate budgets. A change to one never cancels out a regression in the other.

## Interface dispatch in tests and benchmarks

Run `python3 -B tests/interface_cases.py` after `make build/independent` to check both executables. The [meter example](./guide.html#test-and-benchmark-an-interface) uses the same interface call in its test, benchmark and entry. Revision `ca1cab9` rejected the implementation at byte 94. Revision `011881c` passed the test and returned checksum 42. The [measurements](./interface-cases.json) include the corresponding legacy source for v0.23.15.

In 15 alternating pairs after one warmup pair, whole commands with `--json` took a median 83.711 / 85.635 ms for `test` and 83.877 / 87.861 ms for `bench`, release first. Every pair checked the test result or benchmark checksum. These timings include process launch, compilation and case execution. The small arithmetic expression can produce zero-duration samples inside the benchmark and cannot establish a dispatch cost.

### Compiler timings

Three runs of `python3 tools/bench.py --baseline /path/to/previous/arnie --baseline-names uppercase` and three of `make bench BASELINE=/path/to/v0.23.15/arnie` produced no timing warnings. Each row shows the baseline first. The release check took 0.737–0.967 ms less than the candidate, below the 1 ms timing threshold even though the relative increase exceeded 15%.

| Baseline | Check 4,000 in ms | Format 4,000 in ms | Check RSS in bytes |
| --- | ---: | ---: | ---: |
| ca1cab9 | 4.233 / 4.402 | 5.999 / 6.080 | 3,506,176 / 3,473,408 |
| ca1cab9 | 4.176 / 4.196 | 5.753 / 5.671 | 3,506,176 / 3,489,792 |
| ca1cab9 | 4.189 / 4.189 | 5.795 / 5.779 | 3,506,176 / 3,489,792 |
| v0.23.15 | 3.408 / 4.202 | 9.797 / 5.737 | 2,473,984 / 3,473,408 |
| v0.23.15 | 3.345 / 4.312 | 10.078 / 5.999 | 2,457,600 / 3,522,560 |
| v0.23.15 | 3.476 / 4.212 | 10.112 / 5.762 | 2,473,984 / 3,522,560 |

### Memory review

Check RSS rose by 999,424, 1,064,960 and 1,048,576 bytes against the release. All three increases exceeded 15% and the last two reached 1 MiB, so memory still needs review. Native execution RSS grew by one 16 KiB page from 1,458,176 bytes in all six comparisons.

In 31 additional groups rotating the execution order under `/usr/bin/time -l`, the previous and updated compiler both had median check RSS of 3,489,792 bytes against 2,473,984 for the release. Five groups crossed both thresholds. The measurements show an existing gap with little evidence of a change from enabling interface dispatch. See the [page measurements](#file-sizes-and-resident-pages) for the input and executable costs.

## File sizes and resident pages

The uppercase reader uses a regular file's reported length to reserve storage once. It reads to EOF even when this estimate is wrong. The [byte count example](./guide.html#count-the-bytes-read) shows the result. Run `python3 -B tests/frontend_cost.py` after building to exercise both the scanner and driver runtimes. A stable 200,000-byte regular file took one storage request instead of seven. Pipes still grow on demand.

The [raw samples and probe sources](./input-pages.json) compare `efa9fde` and `255d650` in that order. These are whole-process medians across 51 alternating pairs after four warmups and nine separate pairs for peak resident memory. The input order rotates. Each check succeeded with empty output. The last three inputs add 4,096-byte comment lines to a short program to vary source size independently of binding count.

| Input | Check in ms | Peak RSS in bytes |
| --- | ---: | ---: |
| 4,000 declarations then reads | 4.224 / 4.227 | 3,506,176 / 3,506,176 |
| Reverse reads | 4.408 / 4.363 | 3,719,168 / 3,670,016 |
| Interleaved declarations and reads | 4.240 / 4.239 | 3,522,560 / 3,489,792 |
| Scanner and ten imports | 19.008 / 18.897 | 5,636,096 / 5,619,712 |
| 1,000 assignments with map.put | 3.117 / 3.109 | 2,637,824 / 2,555,904 |
| 128 KiB of comments | 1.844 / 1.827 | 2,326,528 / 2,260,992 |
| 1 MiB of comments | 2.927 / 2.847 | 4,325,376 / 3,178,496 |
| 4 MiB of comments | 6.538 / 6.484 | 7,454,720 / 6,324,224 |

The savings exceeded 1 MiB for both large comment inputs. The 4,000-binding case showed no clear change in time or peak memory. Three unchanged runs of `python3 tools/bench.py --baseline /path/to/previous/arnie --baseline-names uppercase` gave check medians of 4.212 / 4.141, 4.228 / 4.192 and 4.140 / 4.145 ms, with RSS falling by one to three 16 KiB pages.

### Review against v0.23.15

Three runs of `make bench BASELINE=/path/to/v0.23.15/arnie` gave the following values. The release comes first.

| Run | Check 4,000 in ms | Format 4,000 in ms | Check RSS in bytes |
| --- | ---: | ---: | ---: |
| 1 | 3.331 / 4.084 | 9.901 / 5.760 | 2,473,984 / 3,489,792 |
| 2 | 3.280 / 4.072 | 9.983 / 5.745 | 2,473,984 / 3,473,408 |
| 3 | 3.290 / 4.180 | 10.061 / 5.821 | 2,473,984 / 3,473,408 |

All six timing warning lists were empty. Checking was 23–27% slower than the release but each increase was under 1 ms. Native execution RSS rose from 1,458,176 to 1,474,560 bytes. Check RSS rose by 1,015,808, 999,424 and 999,424 bytes, above 15% but two or three pages short of 1 MiB. In 31 additional alternating release pairs using `/usr/bin/time -l`, median RSS was 2,473,984 / 3,489,792 bytes. Four pairs crossed both thresholds. The margin is small and the earlier review remains relevant.

### How memory changes during a check

Private optimized builds sampled Darwin `task_vm_info` and `malloc_zone_statistics` at the same points in each scanner. Values are medians in bytes from nine runs at 4,000 bindings. The last column was identical in both builds. The allocator reported 20,971,520 bytes allocated throughout these phases. This includes unused space.

| Phase | Internal before / after change | Live heap |
| --- | ---: | ---: |
| Read 200,684 bytes | 1,261,568 / 1,212,416 | 223,744 |
| End of scan | 1,982,464 / 1,933,312 | 1,010,336 |
| Start resolution | 1,982,464 / 1,933,312 | 1,010,336 |
| After resolution and declarations | 2,326,528 / 2,293,760 | 1,011,456 |
| Return from body checking | 2,392,064 / 2,326,528 | 1,011,456 |
| After source release | 2,392,064 / 2,326,528 | 797,264 |
| After token storage release | 2,392,064 / 2,342,912 | 10,832 |
| Exit | 2,392,064 / 2,342,912 | 9,440 |

The scan added 720,896 internal bytes. The token array requested 786,416 bytes including spare capacity and used 786,432 allocator bytes. During resolution the largest sampled map growth saw 1,256,528 live heap bytes. At body exit internal memory had increased another 393,216 bytes since the scan despite only 1,120 more live heap bytes. Freeing the source and token array released 214,192 and 786,432 heap bytes respectively. Resident memory stayed high. The probe cannot distinguish allocator retention from stacks and other private pages.

### Executable mappings

Separate relinks added only a startup and exit probe to each compiler. These are nine-run medians at exit, before deliberately touching any additional mappings. The release comes first.

| Bindings | External bytes | Internal bytes |
| --- | ---: | ---: |
| 1 | 770,048 / 1,359,872 | 966,656 / 966,656 |
| 1,000 | 786,432 / 1,359,872 | 1,212,416 / 1,441,792 |
| 2,000 | 786,432 / 1,359,872 | 1,392,640 / 1,753,088 |
| 4,000 | 786,432 / 1,359,872 | 1,736,704 / 2,359,296 |

At 4,000 bindings the instrumented gap splits into 573,440 external and 622,592 internal bytes. Touching one byte per page of the main executable's `__TEXT` segment added 573,440 / 1,294,336 external bytes. Subtracting these increments from mapped sizes of 770,048 / 1,933,312 gives an estimated 196,608 / 638,976 bytes already resident, the same estimates as at one binding. Code and constants therefore account for roughly 442,368 bytes of the external gap. The remaining 131,072 bytes could include libraries and other mappings. The estimate assumes no unrelated external changes during the touch. Probes change process layout, so this breakdown applies only to the relinks.

Next, measure token allocation and page reuse across the 32,767-slot growth boundary. Compare contiguous storage against fixed-size chunks with full ranges and random access. Check both memory and lookup time in resolution and body checking before adopting a change.

## Decoded names and file storage

The [measurements](./decoded-names.json) compare `b66f7f5` and `6bec71e` in that order. Each timing is the whole-process median of 101 alternating pairs after four warmups. Memory comes from nine separate peak RSS pairs. Every checked command succeeded with empty output. Both compilers checked the same scanner source graph.

| Input | Check in ms | Peak RSS in bytes |
| --- | ---: | ---: |
| 4,000 declarations then reads | 4.424 / 4.262 | 3,833,856 / 3,522,560 |
| Reverse reads | 4.618 / 4.443 | 4,014,080 / 3,719,168 |
| Interleaved declarations and reads | 4.392 / 4.252 | 3,801,088 / 3,506,176 |
| Scanner and ten imports | 19.544 / 19.157 | 5,767,168 / 5,636,096 |
| 1,000 assignments with map.put | 3.193 / 3.164 | 2,654,208 / 2,621,440 |

### Cost of keeping decoded names

On the first input, resolution and body checking each requested 8,000 slices covering 37,780 bytes. A separate scanner probe verified that every request in the second phase named the same buffer and byte range in the same order as in the first. This ordering is specific to that input. The source remains live through both phases.

In the probe only, retaining each slice through its next use eliminated 237,780 bytes of cumulative requests. The median time from resolution through scanner return fell from 1.232 to 1.136 ms over 51 alternating pairs. Peak RSS rose from 3,588,096 to 3,702,784 bytes in nine pairs measured with `/usr/bin/time -l`. Both variants held a 192,000-byte trace array outside the runtime observer. Tracking arbitrary access orders would add lookup work. The default releases the slices normally and does not keep this index.

### Changes in the compiler

The emitter transfers an already owned result to the caller across scope cleanup. This reduced string ownership calls during resolution from 720,777 to 656,761 and during body checking from 600,539 to 408,527. The counts include immortal strings. The first name after a binding keyword also avoids a redundant spelling scan. Both changes preserve the slice and decode counts. The file reader now grows the returned string's own storage, removing the overlap between an input buffer and a second copy.

In a separate run of 51 rotating groups, the 4,000-binding medians were 4.414 ms at baseline, 4.243 after result transfer, 4.235 after spelling reuse and 4.253 after the input change. Scanner times were 19.735, 19.294, 19.261 and 19.393 ms. The last change traded some time for lower memory use. The linked executable grew from 2,382,552 to 2,382,600 bytes.

### Release comparison

Three runs of `make bench BASELINE=/path/to/v0.23.15/arnie` reported no warnings. The 4,000-binding medians were 4.226, 4.172 and 4.213 ms against 3.370, 3.464 and 3.291 ms. The first run measured peak check RSS at 3,555,328 against 2,473,984 bytes and formatting at 5.777 against 9.971 ms. Checking still takes longer and uses more memory than the release. Three runs of `python3 tools/bench.py --baseline /path/to/previous/arnie --baseline-names uppercase` also reported no warnings.

After `make`, run `python3 -B tests/frontend_cost.py` and try the [decoded label](./guide.html#return-a-decoded-label). Next, measure the resident pages occupied by token labels and ranges against those occupied by the native code and source files. Keep full offsets for wide tokens in any smaller representation.

### Memory review against v0.23.15

All three benchmark reports crossed the memory review threshold of more than 15% and at least 1 MiB. Peak RSS rose by 1,081,344, 1,097,728 and 1,081,344 bytes from 2,473,984 bytes, or 43.7–44.4%. The empty timing warning lists do not clear this memory review.

In [21 additional alternating pairs](./check-residency.json) measured with `/usr/bin/time -l`, the unmodified candidate reached a median of 3,506,176 bytes, up 1,032,192 bytes. Nine pairs crossed the absolute threshold. The difference is close enough to that threshold for a few 16 KiB pages to change the outcome.

To separate file-backed pages from private memory, two private executables linked the same compiler objects and a C exit callback. It read `task_vm_info`, `getrusage` and `malloc_zone_statistics`. The table gives medians across nine alternating pairs in bytes, with the release first. At 4,000 bindings the median resident size at exit matched the sampled peak in both executables.

| Bindings | External memory | Internal memory | Heap still in use |
| --- | ---: | ---: | ---: |
| 1 | 770,048 / 1,343,488 | 917,504 / 950,272 | 10,096 / 9,440 |
| 1,000 | 786,432 / 1,343,488 | 1,179,648 / 1,458,176 | 169,152 / 9,440 |
| 2,000 | 786,432 / 1,343,488 | 1,359,872 / 1,753,088 | 328,896 / 9,440 |
| 4,000 | 786,432 / 1,343,488 | 1,703,936 / 2,342,912 | 648,384 / 9,440 |

At 4,000 bindings the instrumented increase of 1,196,032 bytes splits into 557,056 external and 638,976 internal bytes. Most of the external difference was already present at one binding. External pages include executable and library mappings. This measurement cannot attribute them to a particular compiler component. The internal difference increases with input size even though the candidate releases its working buffers before exit. The 40,000 statement tokens alone occupy 640,000 initialized bytes at 16 bytes each, apart from the file framing tokens. The loaded source adds about 200,000 bytes. These are live working sizes during checking, not an attribution of the internal difference after cleanup. Allocator retention, stacks and private data remain unresolved. The probes also change process layout, so the split describes only the instrumented gap.

Next, sample internal pages before scanning, at resolution, after body checking and after releasing tokens. Pair those readings with allocator statistics at the same boundaries. Measure the executable mappings separately to isolate the fixed cost before changing the token representation.

## Temporary ownership in generated code

The [paired measurements](./map-owners.json) compare `6a99940` with `5fce4d6`. A map result already owns its reference when an immediate assignment takes it. Skipping the extra retain and release also helps the compiler itself, which stores token projections, strings, lists and maps in locals. The default executable shrank from 2,465,512 to 2,382,552 bytes.

Each pair gives the earlier candidate first. Times are whole-process medians of 101 alternating check pairs after four warmups. Peak RSS uses nine separate pairs. Checks required successful exit and empty output. The scanner test used the same updated source graph for both compilers.

| Input | Check in ms | Peak RSS in bytes |
| --- | ---: | ---: |
| 4,000 declarations then reads | 4.508 / 4.399 | 3,801,088 / 3,801,088 |
| Reverse reads | 4.672 / 4.618 | 3,981,312 / 3,997,696 |
| Interleaved declarations and reads | 4.475 / 4.377 | 3,784,704 / 3,801,088 |
| Scanner and ten imports | 19.870 / 19.575 | 5,849,088 / 5,718,016 |
| 1,000 assignments with map.put | 3.262 / 3.269 | 2,686,976 / 2,654,208 |

For the first input, a private scanner build counted calls and timed map_get, map_put and slice with the monotonic clock. The 51 alternating pairs below include instrumentation overhead. Resolution starts at SYNTAX.PROJECT. Body checking starts at SYNTAX.PROJECT_BODIES and includes cleanup through scanner return. Map timing includes work nested inside the two map operations. Ownership counts include retains and releases, including calls on immortal strings.

| Work | Resolution and indexing | Body checking |
| --- | ---: | ---: |
| Map reads and writes in ms | 0.198 / 0.193 | 0.183 / 0.180 |
| Byte slices in ms | 0.116 / 0.116 | 0.114 / 0.110 |
| Token list reads | 80,019 / 80,019 | 64,006 / 64,006 |
| Token ownership calls | 216,046 / 136,024 | 40,005 / 40,005 |
| Map ownership calls | 16,162 / 8,080 | 136,024 / 96,010 |
| String ownership calls | 1,040,979 / 720,777 | 760,555 / 600,539 |
| Of those, inside map reads and writes | 8,268 / 8,268 | 16,184 / 16,184 |

The release comparison remains open. Three runs of `make bench BASELINE=/path/to/v0.23.15/arnie` all warned on check_4000. The candidate medians were 4.349, 4.334 and 4.383 ms against 3.310, 3.295 and 3.352 ms. The first run measured 3,817,472 against 2,473,984 bytes of peak RSS. Formatting took 5.877 against 10.163 ms. Three comparisons with the earlier candidate using `python3 tools/bench.py --baseline /path/to/previous/arnie --baseline-names uppercase` raised no warnings.

Run `python3 -B tests/frontend_cost.py` after `make` to check the [map example](./guide.html#keep-a-map-snapshot) ownership rules. Each phase still builds 8,000 byte slices. Next, measure how much repeated identifier decoding can be avoided without extending the lifetime of source buffers or increasing peak memory.

## Scanner work and list capacity

The [measurements](./scanner-costs.json) compare `889e8b3` and `a889eae`. Median whole-check time decreased on 18 of 19 workloads over 51 alternating pairs after warmup. The 4,000-binding difference is small relative to run-to-run variation. Peak RSS fell on 14 workloads in nine separate paired invocations of `/usr/bin/time -l`. Each cell gives the previous value first.

| Workload | Whole check in ms | Peak RSS in bytes |
| --- | ---: | ---: |
| 4,000 declarations | 4.477 / 4.451 | 3,817,472 / 3,801,088 |
| Reverse reads | 4.702 / 4.669 | 3,997,696 / 3,981,312 |
| Mixed lookup | 4.450 / 4.343 | 3,801,088 / 3,768,320 |
| Colliding names | 2.195 / 2.163 | 2,654,208 / 2,637,824 |
| Field reads | 2.041 / 2.042 | 2,441,216 / 2,424,832 |
| Record constructors | 2.286 / 2.284 | 2,588,672 / 2,572,288 |
| Nested interpolation | 4.946 / 4.876 | 3,391,488 / 3,375,104 |
| Scanner and ten imports | 19.945 / 19.813 | 5,816,320 / 5,849,088 |

### Inside a linked check

The following medians use 51 runs per revision in alternating order. A probe in separate linked executables timestamps file reads and scanner boundaries on the same 4,000-binding program. Setup includes host work before the scanner's file read. Classification includes token construction and append. Growth measures the time inside observed list reallocations during scanning, subtracted from classification. These short intervals include clock overhead. The linked total runs from entry through exit before process teardown. Individual phase medians need not sum to it.

| Revision | Setup ms | Read ms | Validate ms | Classify ms | Grow ms | Linked total ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `889e8b3` | 0.175 | 0.035 | 0.137 | 0.477 | 0.017 | 2.903 |
| `78d0a73` direct bracket tests | 0.175 | 0.034 | 0.137 | 0.424 | 0.017 | 2.858 |
| `13424d4` reuse initials | 0.174 | 0.035 | 0.137 | 0.423 | 0.018 | 2.856 |
| `01a1df1` reuse indentation | 0.172 | 0.035 | 0.137 | 0.405 | 0.017 | 2.833 |
| `a889eae` smaller growth steps | 0.175 | 0.035 | 0.137 | 0.414 | 0.017 | 2.853 |

The fixed punctuation checks and initial-byte index reduced reads of literal bytes from 144,106 to 64,105. Reusing initial bytes and indentation reduced source reads from 589,371 to 509,369. The separate physical-file validation still examines every byte. The scanner preserves the original newline and space spans when looking through indentation for a continuation dot.

The `scan-counts` and `scan-stages` keys use the revision order in the table with labels `889`, `delim`, `initial`, `continuation` and `candidate`. Counts report literal reads, source reads and consecutive reads at the same source index through the first spelling check. Time samples give nanoseconds ending at each named boundary. Memory rows give peak RSS, sampled interval heap peak, current heap use, reserved heap, external bytes, internal bytes and resident bytes.

### Storage and release comparison

At 256 KiB of initialized list data, growth changes from doubling plus one slot to adding half the length plus one. The [list example](./guide.html#list-storage-counters) shows the extra growth step on 100,000 integers. All elements and the shared prefix are unchanged. The 4,000-binding program reserved 786,416 bytes of token slots against 1,048,560 previously. Peak observed heap use fell from 1,531,920 to 1,269,776 bytes. Those values are medians of three separate runs sampling the allocator after successful requests and at phase boundaries. Samples can miss intermediate peaks.

The instrumented task's final resident size rose from 3,948,544 to 4,014,080 bytes. Its external component held at 1,359,872 bytes. Reserved slots need not be physically resident and the allocator can retain pages. The smaller growth step increased linked time by 0.020 ms compared with the preceding revision. Large lists can require more reallocations and some final lengths can land on a larger capacity than before.

Three unmodified benchmark comparisons with `889e8b3` gave 4,000-binding medians of 4.534, 4.463 and 4.480 ms previously and 4.358, 4.468 and 4.519 ms now. The next three reports compare v0.23.15 against the candidate. They gave 3.392, 3.330 and 3.456 ms previously and 4.388, 4.464 and 4.527 ms now. Two flagged `check_4000`. The first difference was just below the one-millisecond floor. The first release comparison measured formatting at 6.085 against 10.220 ms and peak check RSS at 3,866,624 against 2,473,984 bytes. Performance review remains open.

Run `make`, then `python3 -B tests/frontend_cost.py` for deterministic checks. Run `make bench BASELINE=/path/to/previous/arnie` for the release comparison. Resolution and indexing now take 0.678 ms and body checking through exit takes 0.660 ms. Next, separate native map work from token and string ownership in those phases.

## String comparisons and process memory

The [measurements](./linked-residency.json) compare `61a2723` and `2db5636`, previous value first. Median whole-check time fell on all 19 workloads. The table shows 51 alternating pairs after warmup with rotating workload order. Peak RSS comes from nine separate paired invocations of `/usr/bin/time -l` and fell on seven workloads.

| Workload | Whole check in ms | Peak RSS in bytes |
| --- | ---: | ---: |
| 4,000 declarations | 4.965 / 4.504 | 3,833,856 / 3,801,088 |
| Reverse reads | 5.182 / 4.707 | 4,014,080 / 3,997,696 |
| Mixed lookup | 4.767 / 4.450 | 3,817,472 / 3,833,856 |
| Colliding names | 2.201 / 2.166 | 2,654,208 / 2,670,592 |
| Field reads | 2.067 / 2.032 | 2,392,064 / 2,441,216 |
| Record constructors | 2.340 / 2.258 | 2,572,288 / 2,588,672 |
| Nested interpolation | 5.672 / 4.981 | 3,342,336 / 3,391,488 |
| Scanner and ten imports | 21.915 / 20.026 | 5,881,856 / 5,783,552 |

The 4,000-binding check made 1,690,709 string and byte comparisons. Length already ruled out 1,152,975 pairs. A further 332,049 equal-length pairs shared storage, and 188,019 had different first bytes. The runtime now asks `memcmp` to compare 17,666 pairs, down from 537,734. The [byte sequence example](./guide.html#compare-byte-sequences) covers aliases, embedded zeros and distinct characters with the same leading UTF-8 byte.

Each change was also tested separately against `61a2723`. Across 51 pairs, shared storage detection reduced the whole-check median from 5.107 to 4.685 ms. Testing the first byte alone reduced it from 5.106 to 4.769 ms. These comparisons used separate runs, so their savings cannot be added. The inline ownership guard excludes 3,345,261 immortal references from 3,818,076 source-level requests to update counts. On its own it had little effect on linked timing at 3.358 against 3.346 ms. Forcing a separate update call cost 3.583 against 3.352 ms and was discarded.

### Linked compiler measurements

The linked probe uses the normal scanner, driver and compatibility objects with an instrumented entry point. It compares equivalent 4,000-binding programs with the spelling each compiler accepts. Timing measures entry through exit before process teardown and excludes launch. Each time is the median of 51 runs. Three separate memory runs sampled the allocator after successful observed requests, including declaration storage resizing in the earlier compiler, and sampled the task at phase boundaries. The table reports median observed allocator peaks and the final task samples. These samples include the probe, can miss intervening peaks and are separate from the unmodified command measurements above.

| Revision | Linked ms | Allocator peak in bytes | External bytes | Internal bytes | Resident bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| v0.23.15 | 1.770 | 652,544 | 802,816 | 1,736,704 | 2,539,520 |
| 37e8ee5 | 3.371 | 1,600,592 | 1,343,488 | 2,605,056 | 3,948,544 |
| 61a2723 | 3.366 | 1,531,920 | 1,376,256 | 2,654,208 | 4,030,464 |
| 2db5636 | 2.853 | 1,531,920 | 1,376,256 | 2,605,056 | 3,981,312 |

From `37e8ee5` to `61a2723`, peak sampled heap use fell 68,672 bytes while external and internal residency rose 32,768 and 49,152 bytes respectively. External memory includes file-backed mappings and shared libraries. Internal memory includes pages retained by the allocator. The new equality checks leave the sampled heap peak unchanged.

The v0.23.15 compiler spent 0.572 ms collecting declarations and 1.191 ms checking bodies through exit. The newer compiler does more work before body checking. In `2db5636`, startup inside the entry point and scanning took 0.798 ms, spelling 0.158 ms, parsing and expansion 0.569 ms, resolution and indexing 0.669 ms and body checking through exit 0.652 ms. These phases split the work differently. Parsing showed the largest reduction from `61a2723`, down from 0.781 ms. The largest remaining phase is scanning and input setup. Next, separate input loading, token classification and buffer growth there.

In the raw data, linked time rows give nanoseconds since the preceding boundary. Linked memory rows give high-water RSS, sampled interval heap peak, current heap use, allocator reservation, external memory, internal memory and resident bytes. The `counts` rows give the ending boundary, equality requests, length mismatches, equal-length aliases, differing first bytes, full comparison requests, ownership requests, immortal arguments and entries to the update routine. The isolated variants use `shared` for alias detection, `first` for first-byte rejection, `owned` for the inline guard and `guard` for the discarded forced-call experiment.

### Release comparison

Three unchanged benchmark runs against `61a2723` moved 4,000-binding checks from 4.891, 4.983 and 4.898 ms to 4.456, 4.503 and 4.501 ms. The v0.23.15 comparison still warns on `check_4000` at 4.432 against 3.319 ms. Peak RSS was 3,883,008 against 2,473,984 bytes. Formatting took 6.089 against 10.413 ms. The 2,000 to 4,000 ratio was 1.439.

```sh
make
python3 -B tests/frontend_cost.py
python3 -B tools/bench.py --baseline /path/to/61a2723/build/arnie --baseline-names uppercase
make bench BASELINE=/path/to/v0.23.15/build/arnie
```


## Constructor labels and declaration order

The [measurements](./declaration-order.json) compare `37e8ee5` and `6aa20c3`, previous value first. This experiment reduced repeated reads and allocated storage. Peak process RSS increased, and the 4,000-binding check was slightly slower. Performance review remains open.

The table uses 51 alternating pairs for whole checks, rotating 19 workloads after warmup. Instrumented resolution and indexing CPU time and separate `/usr/bin/time -l` peak RSS runs use nine pairs after warmup. Whole checks include process startup.

| Workload | Resolution and indexing in ms | Whole check in ms | Peak RSS in bytes |
| --- | ---: | ---: | ---: |
| 4,000 declarations in order | 0.795 / 0.806 | 4.917 / 4.961 | 3,784,704 / 3,833,856 |
| Reverse order | 0.962 / 1.022 | 5.067 / 5.173 | 3,883,008 / 3,981,312 |
| Shuffled order | 0.988 / 1.051 | 5.117 / 5.226 | 3,883,008 / 3,997,696 |
| Even positions then odd | 0.978 / 1.033 | 5.105 / 5.141 | 3,883,008 / 3,981,312 |
| 512 sibling scopes | 0.446 / 0.438 | 3.092 / 3.140 | 2,899,968 / 2,981,888 |
| 512 siblings reusing names | 0.426 / 0.421 | 3.082 / 3.086 | 2,899,968 / 2,965,504 |
| Nested interpolation | 0.469 / 0.373 | 5.721 / 5.649 | 3,293,184 / 3,342,336 |
| Scanner and imports | 3.512 / 3.491 | 21.595 / 21.807 | 5,718,016 / 5,832,704 |
| Colliding names | 0.166 / 0.165 | 2.214 / 2.215 | 2,605,056 / 2,654,208 |
| Field reads | 0.091 / 0.087 | 2.030 / 2.011 | 2,375,680 / 2,408,448 |
| Record constructors | 0.128 / 0.123 | 2.312 / 2.348 | 2,506,752 / 2,572,288 |

The [constructor example](./guide.html#inspect-local-scope) shows how the resolver distinguishes a label from a parameter. In a program with one initial record and 512 repeated constructions, all 513 repeated reads of `=` disappeared. Reusing lookahead also removed 3,000 comma reads and 1,500 plus-sign reads in nested interpolation. Constructor resolution took slightly less CPU time while the whole command remained slower.

For 4,000 declarations followed by their uses in order, the resolver still holds 4,000 distinct map keys and one temporary probe. These occupy 118,920 requested bytes at peak. Keeping full token indices in declaration order and deferring the spelling list reduced live list bytes above phase entry from 65,640 to 32,880. Shuffled, reverse and alternating reads still require 65,640 bytes, with no additional decoded strings. A single out-of-order local read now needs only one saved token index. Swapping two reads in each of 256 siblings previously raised list allocations from 517 to 773 in the intermediate implementation. Both orders now use 517.

Native map storage during growth fell from 196,736 to 147,584 bytes for in-order reads and from 327,872 to 245,952 for the other three orders. A 4,096-entry table has 8,192 bucket positions, now using 32,768 bytes. Larger capacities than `UINT32_MAX` use full-width `size_t` positions. The boundary test exercises the accessor with synthetic capacities on either side, without allocating billions of entries. Rebuilding after growth, copying and deletion preserves insertion order.

Each `resolution_counts` row lists token reads, consecutive reads of the same slot in one buffer, repeated line endings, repeated dots, decode calls, peak live decoded strings, their peak requested bytes, peak map backing bytes, peak list capacity bytes above entry, and repeated equals signs, commas and plus signs. The five stages are `37e8ee5`, `bcfa4fa`, `8e4a3fc`, `ea244cf` and `6aa20c3`. The allocation peaks occur independently and exclude other resident memory. Only five of 19 whole-check medians improved. Next, measure page residency by phase in the linked executable and isolate the cost of building the spelling index on the first sparse reads.

All three benchmark runs against `37e8ee5` were below the warning thresholds. Check medians moved from 4.899, 4.844 and 4.815 ms to 4.952, 4.966 and 4.851 ms. The v0.23.15 comparison warns on `check_4000` at 5.022 against 3.401 ms. Peak RSS was 3,833,856 against 2,473,984 bytes. Formatting took 6.575 against 9.832 ms. The 2,000 to 4,000 ratio was 1.550.

Run the regressions and compare against separate baseline builds.

```sh
make
python3 -B tests/frontend_cost.py
python3 -B tools/bench.py --baseline /path/to/37e8ee5/build/arnie --baseline-names uppercase
make bench BASELINE=/path/to/v0.23.15/build/arnie
```


## Name lifetimes and reference lookahead

The [measurements](./scope-lifetimes.json) compare `fb233ce` and `8f6c99c`, previous value first. Each row gives medians of nine alternating samples after warmup. Resolution and indexing use a separate instrumented build to measure phase CPU time. Whole checks include process startup. Peak RSS comes from separate invocations with `/usr/bin/time -l`.

| Workload | Resolution and indexing in ms | Whole check in ms | Peak RSS in bytes |
| --- | ---: | ---: | ---: |
| 4,000 bindings and 4,000 reads | 0.829 / 0.805 | 5.062 / 4.974 | 3,833,856 / 3,768,320 |
| 512 sibling scopes with distinct second names | 0.452 / 0.453 | 3.177 / 3.156 | 3,031,040 / 2,850,816 |
| 512 siblings reusing a name | 0.487 / 0.433 | 3.204 / 3.089 | 2,981,888 / 2,867,200 |
| 512 colliding names | 0.182 / 0.166 | 2.256 / 2.273 | 2,654,208 / 2,555,904 |
| 512 field reads | 0.109 / 0.095 | 2.092 / 2.038 | 2,424,832 / 2,392,064 |
| 512 record constructions | 0.144 / 0.131 | 2.343 / 2.539 | 2,555,904 / 2,490,368 |
| Scanner and ten imports | 3.378 / 3.523 | 21.956 / 21.740 | 5,750,784 / 5,750,784 |

For 4,000 bindings, all 4,000 repeated token reads examined line endings. Reusing lookahead eliminated these repeats, reducing resolution reads from 84,019 to 80,019. All 512 repeats disappeared on the collision case. On field reads, the resolver avoided rereading 513 dots and 513 line endings. The [field example](./guide.html#inspect-local-scope) illustrates the distinction between a receiver and a member.

Each sibling declares two locals, reads the second before the first, then references an outer binding. With distinct second names, the peak number of decoded strings fell from 515 to 4 and their requested bytes from 17,388 to 124. Reusing the second spelling lowered the old decoded-string peak to 5, but each sibling still needed a synthetic read key. Map storage peaked at 49,664 bytes either way. Releasing each child’s read set reduced that peak to 4,544 bytes. Omitting unused I/O signatures brought it to 2,176. The checker still installs those signatures when any module contains a possible I/O identifier. A quoted string alone does not trigger them.

Each `resolution_counts` row lists token reads, consecutive reads of the same slot in one buffer, repeated line endings, repeated dots, decode calls, peak live decoded strings, peak bytes for those strings and peak map backing bytes. The probe tracks decoded strings until final release, including the string header and terminator. Maps include spare capacity and overlapping tables during growth. These peaks may occur separately. The stages are `fb233ce`, `631d851`, `e9a4223` and `8f6c99c`. On the 4,000-binding input all 4,001 peak decoded strings and 196,736 peak map bytes remain. RSS declined on 14 of 16 inputs, stayed level on the scanner and rose by 32,768 bytes for literal strings.

A second run alternated compiler order and rotated the 16 workloads for 51 measured pairs after warmup. Whole-check medians for distinct siblings went from 3.170 to 3.094 ms. Binding checks were nearly level at 5.027 and 5.035 ms. Record constructions remained slower at 2.371 and 2.425 ms. Next, profile the repeated equals signs in constructor labels and the cost of keeping decoded keys for the entire lifetime of a large single scope.

The three unchanged benchmark runs against `fb233ce` gave no warnings and showed no consistent 4,000-binding timing gain. Check medians moved from 5.066, 5.174 and 5.060 ms to 5.069, 5.065 and 5.080 ms. The v0.23.15 comparison still warns on `check_4000` at 5.087 against 3.503 ms. Peak RSS was 3,784,704 against 2,473,984 bytes. Formatting took 6.765 against 10.268 ms. Check time grew by 1.471× from 2,000 to 4,000 bindings.

Run the storage regressions and compare with separate baseline builds.

```sh
make
python3 -B tests/frontend_cost.py
python3 -B tools/bench.py --baseline /path/to/fb233ce/build/arnie --baseline-names uppercase
make bench BASELINE=/path/to/v0.23.15/build/arnie
```


## Resolver token reads and scope storage

The [paired measurements](./resolver-projections.json) compare `08b435c` and `0d80724`. The table gives medians of nine alternating samples after warmup. The resolution column measures CPU time between project resolution and body checking in a separate instrumented translation. Whole checks include process startup. Each pair lists the previous value first.

| Workload | Resolution and indexing in ms | Whole check in ms | Peak RSS in bytes |
| --- | ---: | ---: | ---: |
| 4,000 bindings and 4,000 reads | 0.945 / 0.804 | 5.062 / 5.007 | 3,899,392 / 3,817,472 |
| 1,500 nested interpolations | 0.640 / 0.473 | 5.915 / 5.806 | 3,342,336 / 3,309,568 |
| Scanner and ten imports | 3.661 / 3.383 | 21.628 / 21.351 | 5,783,552 / 5,718,016 |

On the first workload, avoiding a second visit to statement heads reduced token reads from 112,020 to 104,019. Carrying the preceding kind and deferring lookahead brought this to 92,019. Decoding the current token directly brought it to 84,019. These changes leave 8,000 slices and 8,000 decodes covering 37,780 bytes. Each name still has its original source range.

In the data, each `resolution_counts` row records token reads, consecutive reads of the same slot, steps back one slot, steps forward one slot, tag projections, slices, decodes and bytes sliced. Adjacent reads count only within one backing store. The `resolution_comparisons` counts include all string equality calls during the phase. Classifying short tags before testing declaration markers helped bring that count from 1,061,279 to 605,225 on the first workload.

A binding now takes 16 bytes on ARM64, down from 24. Moving depth to the scope reduced cumulative list allocation requests in this phase from 196,600 to 131,176 bytes. Those requests include growth and differ from process peak RSS. Follow the [nested match](./guide.html#inspect-local-scope) to see a parameter survive a branch with no new bindings.

Whole checks improved on 12 of 14 inputs. The colliding pairs rose from 2.309 to 2.348 ms and 512 field reads from 2.021 to 2.091 ms. The three benchmark comparisons with `08b435c` had no warnings. Their 4,000-binding check medians changed from 5.084, 5.099 and 4.996 ms to 4.784, 4.926 and 4.954 ms.

The v0.23.15 comparison still warns on `check_4000` at 4.849 against 3.342 ms. Peak RSS was 3,833,856 against 2,473,984 bytes. Formatting took 6.471 against 9.981 ms. The 2,000 to 4,000 check ratio was 1.455. Next, measure how often reference lookahead revisits a token and how much memory decoded names retain across scope exits, including the field and collision cases.

Run these commands with separate builds of both baselines.

```sh
make
python3 -B tests/frontend_cost.py
python3 -B tools/bench.py --baseline /path/to/08b435c/build/arnie --baseline-names uppercase
make bench BASELINE=/path/to/v0.23.15/build/arnie
```


## Token ranges and lookup costs

The [measurements](./token-ranges.json) compare `c905d15` and `2585c12` on the same inputs. On ARM64 a significant token previously used 24 bytes. Its eight-byte kind pointer accounted for 524,280 bytes of reserved capacity on the 4,000-pair workload. The tags observed on these inputs were shared literals. Keeping that pointer and packing both offsets reduced the record to 16 bytes. The wide representation preserves offsets through 2⁶³ − 1. Run `python3 -B tests/frontend_cost.py` after `make` to exercise both the ordinary representation and synthetic wide tokens, including EOF at the maximum offset.

| Workload | Peak token capacity in bytes before / after | Peak RSS in bytes before / after | Whole check in ms before / after |
| --- | ---: | ---: | ---: |
| 4,000 binding pairs | 1,572,840 / 1,048,560 | 4,145,152 / 3,915,776 | 5.749 / 5.082 |
| 1,500 nested interpolations | 1,769,808 / 1,179,872 | 3,833,856 / 3,342,336 | 6.400 / 5.903 |
| Scanner and ten imports | 3,883,512 / 2,589,008 | 7,094,272 / 5,799,936 | 23.017 / 21.744 |

These are medians of nine alternating samples after warmup. Peak capacity counts live token buffers including spare slots. Process RSS also includes other allocations and the loaded executable. On binding pairs, scanning took 0.648 ms against 0.969, spelling 0.223 against 0.333 and parsing with expansion 0.770 against 0.906. Resolution and indexing changed little at 0.935 against 0.932. The spelling pass reused the preceding token kind, reducing token reads from 80,009 to 40,005 and tag projections from 316,039 to 40,005. Checking the declaration context only for failed spellings reduced comparison work.

The compact representation added projection calls. On 4,000 pairs the scanner initially called stream cleanup 1,581,067 times, up from 1,197,013. No function in this compiler run opened a stream handle. Emitting cleanup only for functions that receive fresh handles removed all those calls. The stream tests exercise early returns, tail recursion, a caller’s live writer and an interface method opening a reader.

In the raw report, `token_counts` starts with record and pointer widths. Each subsequent group contains token reads, tag projections, token ownership calls and ownership calls with dynamic tags. Groups are scanning, spelling, parsing and expansion, resolution and indexing, then body checking and teardown. `spelling_comparisons` counts string comparisons inside the spelling passes. `cleanup_calls` counts actual invocations throughout the check. Each stage reads the same final input files.

Three runs of `python3 -B tools/bench.py --baseline /path/to/c905d15/build/arnie --baseline-names uppercase` gave 4,000-binding checks of 4.979–5.192 ms against 5.625–5.781 ms. Formatting took 6.574–6.722 versus 7.469–7.623 ms. Peak check RSS ranged from 3,883,008 to 3,915,776 bytes against 4,128,768 to 4,145,152.

Against v0.23.15, checking 4,000 bindings took 5.104 versus 3.414 ms, formatting took 6.636 versus 10.118 ms and peak check RSS was 3,932,160 versus 2,473,984 bytes. The 4,000-binding check still warned. Next, measure repeated token projections during resolution and indexing, especially neighboring token reads and the cost of decoding a name after its kind has already been read.

## Identifier decoding and map probes

The [measurements](./name-distributions.json) compare `09acd21` with `5267cc2` on identical inputs. Each program in the table binds names to integers, then reads each name once in declaration order. The resolver decodes each name twice. The old map index put many unrelated names in the same probe sequences. Folding the upper bits of FNV-1a into the bucket index and reusing an empty slot on a unique append reduced the number of visits.

| Keys | Bytes decoded | Bucket visits before / after | Resolution and indexing in ms before / after |
| --- | ---: | ---: | ---: |
| 4,000 ordinary binding pairs | 37,780 | 193,620 / 25,723 | 1.138 / 0.943 |
| 4,000 serial names from V0000 | 40,000 | 191,066 / 25,964 | 1.166 / 0.937 |
| 4,000 serial names with a long prefix | 360,000 | 191,066 / 26,149 | 1.691 / 1.549 |
| 4,000 dispersed names | 72,000 | 33,497 / 26,159 | 1.031 / 1.027 |
| 512 combinations of B0 and AQ | 19,456 | 570,152 / 4,113 | 0.822 / 0.191 |

Each 4,000-name distribution made 20,733 native searches before and 16,673 after, including growth. For ordinary binding pairs the hash change alone reduced visits to 32,992. Reusing the insertion slot removed another 7,269 visits. Serial and long-prefix names differ by a factor of nine in decoded bytes. They now visit nearly the same number of slots, but the long names still require hashing 733,531 bytes versus 89,491. This comparison measures both byte costs together. The longest search on dispersed names increased from 16 to 22 slots.

Skipping unqualified lookup work for field names reduced decodes from 1,038 to 524 in both 512-operation record tests. The constructor workload visited more slots, 2,415 against 1,958. On the scanner and ten imported files, decodes fell from 24,828 to 22,785. Whole checks took 22.664 versus 22.700 ms and peak RSS was 6,766,592 versus 6,717,440 bytes. For 1,500 nested interpolations checks took 6.398 versus 6.305 ms and peak RSS was 3,866,624 versus 3,833,856 bytes.

Each `resolution_counts` row lists slices, sliced bytes, decodes, decoded bytes, searches, visits, longest search, bytes hashed, token-kind calls and a single instrumented CPU tick count. The timing columns above use separate phase medians from nine alternating runs after warmup. Run `python3 -B tests/frontend_cost.py` after `make` for deterministic probe and decode checks and the [map example](./guide.html#maps-and-symbol-lookup) for native runtime counters.

Three runs of `python3 -B tools/bench.py --baseline /path/to/09acd21/build/arnie --baseline-names uppercase` gave 4,000-binding checks of 5.670–5.746 ms against 5.981–6.141 ms. Formatting took 7.405–7.606 versus 7.797–7.954 ms. Peak check RSS ranged from 4,128,768 to 4,194,304 bytes against 4,145,152 to 4,161,536. The ranges overlap.

Against v0.23.15, checking 4,000 bindings took 5.796 versus 3.326 ms, formatting took 7.467 versus 10.345 ms and peak check RSS was 4,145,152 versus 2,473,984 bytes. Checks at 2,000 and 4,000 bindings still warned. Peak token capacity for binding pairs stayed at 1,572,840 bytes. Next, measure how much of that capacity belongs to token-kind pointers and compare a compact representation on scanning, parsing and nested interpolation.

## Expression ownership and body checking

The checker reuses matched literal kinds and statement heads. It decodes a statement’s assignment target only when needed, borrows the current unit for atomic expressions and reads arithmetic tracking metadata once per block. Run `python3 -B tests/frontend_cost.py` after `make` to exercise ownership, lookup counts, annotated assignments, literal limits and nested diagnostics.

| Workload | Token-kind reads before / after | Decodes before / after | Unit retains before / after | Body time in ms before / after |
| --- | ---: | ---: | ---: | ---: |
| 4,000 binding pairs | 72,006 / 48,006 | 8,000 / 8,000 | 48,006 / 16,006 | 1.061 / 0.882 |
| 4,000 mixed reads | 60,006 / 40,006 | 12,000 / 8,000 | 44,006 / 12,006 | 1.276 / 0.999 |
| 1,500 nested interpolations | 235,520 / 231,016 | 9,002 / 7,502 | 100,513 / 27,009 | 2.364 / 1.954 |

The [raw measurements](./ownership-timings.json) compare `188af68` and `966b2d5` on the same candidate sources. Each `body_counts` row records token-kind calls, slices, decodes, retains of managed strings, all string retain calls, then list, map, unit and token retain calls, followed by string and byte allocations. Private builds count operations from project body entry to completion. On binding pairs, map retain calls fell from 104,004 to 64,004 and allocations stayed at 8,004.

Nine alternating samples after warmup gave whole-check medians of 6.378 versus 6.753 ms on nested interpolations and 22.564 versus 23.166 ms on the scanner with ten imports. Peak RSS rose from 3,817,472 to 3,866,624 bytes for nested interpolation and from 6,684,672 to 6,782,976 bytes for the scanner.

Three runs of `python3 -B tools/bench.py --baseline /path/to/188af68/build/arnie --baseline-names uppercase` gave 4,000-binding check medians of 6.003–6.091 ms against 6.212–6.401 ms. Formatting took 7.864–8.019 versus 8.027–8.252 ms. Peak check RSS ranged from 4,145,152 to 4,177,920 bytes against 4,161,536 to 4,194,304. The ranges overlap.

Against v0.23.15, checking 4,000 bindings took 6.059 versus 3.425 ms, formatting took 7.832 versus 10.076 ms and peak check RSS was 4,145,152 versus 2,473,984 bytes. Checks at 2,000 and 4,000 bindings still warned. Resolution and indexing took 1.129 ms on binding pairs. Next, separate the cost of decoding identifier bytes in that phase from the cost of native map probes under different name distributions.

## Token capacity and interpolation

The scanner records whether each file needs expansion while reading its strings. Embedded expressions reuse the physical file’s UTF-8 validation and omit synthetic terminators when indentation is closed. The project drops completed files in batches during expansion. Run `python3 -B tests/frontend_cost.py` after `make` to check growth, live capacity, escaped strings and invalid inputs.

| Workload | Physical slots used / reserved | Expansion peak used / reserved in `c1ecc26` | Expansion peak used / reserved in `1ff9394` | Growths with multiple streams before / after |
| --- | ---: | ---: | ---: | ---: |
| 4,000 binding pairs | 40,005 / 65,535 | No expansion | No expansion | 0 / 0 |
| 1,500 nested interpolations | 4,510 / 8,191 | 45,019 / 73,744 | 45,017 / 73,742 | 12,015 / 6,015 |
| Scanner with ten imports | 64,268 / 88,053 | 136,238 / 192,497 | 103,608 / 153,621 | 1,732 / 690 |
| Eight imported files with 512 interpolations each | 20,624 / 32,791 | 69,899 / 98,322 | 51,865 / 69,655 | 4,192 / 96 |

The [raw results](./stream-timings.json) compare `c1ecc26` and `1ff9394` on identical candidate inputs. The `stream_counts` arrays start with used and reserved slots at project indexing. Two groups of seven values follow, first for scanning and then for expansion. They count live slots used at peak capacity, peak capacity, reallocations, reallocations that moved storage, reallocations with multiple token buffers live, cumulative slots requested by reallocations and token appends. Each slot occupies 24 bytes. The physical scan for 4,000 pairs grew 15 times in both builds.

Nine alternating samples after warmup put median nested interpolation checks at 6.804 ms against 6.997 ms. Parsing and expansion took 1.136 versus 1.409 ms. Peak RSS remained 3,833,856 bytes. The scanner graph used 6,651,904 versus 7,454,720 bytes of peak RSS and took 23.248 versus 23.448 ms. The eight-file import case used 4,177,920 versus 4,554,752 bytes and took 6.846 versus 7.144 ms.

Three runs of `python3 -B tools/bench.py --baseline /path/to/c1ecc26/build/arnie --baseline-names uppercase` yielded 4,000-binding check medians of 6.132–6.375 ms against 6.256–6.430 ms. The ranges overlap. Peak check RSS was 4,145,152–4,194,304 versus 4,227,072–4,259,840 bytes. Formatting took 8.058–8.138 versus 8.192–8.416 ms.

Against v0.23.15 the 4,000-binding check took 6.202 versus 3.421 ms, formatting took 8.130 versus 10.218 ms and peak check RSS was 4,177,920 versus 2,473,984 bytes. Checks at 2,000 and 4,000 bindings still warned. Next, profile the time spent reading token kinds and identifiers during body checking, including their reference-count operations.

## Resolution storage and map probes

The resolver now tracks the initial sequence of read declarations in each scope with one count. Later reads beyond a gap and references into ancestor frames still use a map. A lookup returns the read status together with the insertion key. Ordinary name probes borrow the active map directly. Run `python3 -B tests/frontend_cost.py` after `make` to check peak storage, reverse reads, collisions, parent references and unused variables.

| 4,000 binding and read pairs | Live token and map peak in bytes | Live map peak in bytes | Bucket searches | Slots visited | Map retain calls |
| --- | ---: | ---: | ---: | ---: | ---: |
| `146f377` | 1,900,712 | 327,872 | 48,822 | 464,063 | 24,143 |
| Return read status with key | 1,900,712 | 327,872 | 40,823 | 386,340 | 24,143 |
| Track a prefix of read declarations | 1,769,576 | 196,736 | 20,733 | 193,620 | 16,155 |
| Borrow the active map | 1,769,576 | 196,736 | 20,733 | 193,620 | 8,155 |

The [raw measurements](./resolution-timings.json) compare `146f377` with `5a11e7b` on the same sources. The `resolution_counts` arrays record combined peak bytes, map peak bytes, bucket searches, slot visits, longest search, then list, map and binding retain calls during resolution and indexing. Map storage includes the table, keys, values and bucket slots, including overlapping tables during growth. Token capacity includes unused slots. These counts exclude separate string allocations and other lists. The native bucket counts include insertion and rehashing. The user-facing `--stats` command counts name comparisons in explicit collision buckets.

Across nine alternating samples after warmup, median resolution and indexing time fell from 1.617 to 1.122 ms on the binding pairs. Whole checks went from 6.825 to 6.351 ms on these pairs, 6.804 to 6.364 ms on mixed reads, 24.024 to 23.367 ms on the scanner and ten imports, and 7.196 to 7.282 ms on 1,500 nested interpolations.

Three runs of `python3 -B tools/bench.py --baseline /path/to/146f377/build/arnie --baseline-names uppercase` recorded 4,000-binding check medians of 6.260–6.411 ms against 6.785–6.880 ms. Formatting took 8.318–8.449 ms against 8.906–8.973 ms. Peak check RSS was 4,194,304–4,276,224 bytes against 4,259,840–4,308,992. The ranges overlap. Token capacity remained 1,572,840 bytes.

Against v0.23.15 the 4,000-binding check took 6.269 versus 3.394 ms, formatting took 8.053 versus 9.849 ms and peak check RSS was 4,259,840 versus 2,473,984 bytes. Checks at 2,000 and 4,000 bindings still warned. The 1,000-binding case cleared the threshold in this run. Next, compare used and reserved token slots through scanning and expansion, including the cost of reallocation when both token streams are live.

## Parser reads and cursor ownership

The parser now passes the token list separately from the cursor, reuses matched token kinds and stops advancing at the EOF slot. Checking valid statements skips recovery and the postorder node numbering used by `parse`. Run `python3 -B tests/frontend_cost.py` after `make` to check reads, ownership, postorder rows, recovery and error ranges.

| 4,000 binding and read pairs | Lookups | Consecutive reads of the same position | Cursor retains | List retains |
| --- | ---: | ---: | ---: | ---: |
| `6d87076` | 120,013 | 80,008 | 328,023 | 328,036 |
| Reuse matches | 72,009 | 32,004 | 328,023 | 328,036 |
| Borrow tokens separately | 72,009 | 32,004 | 328,023 | 13 |
| Skip dump and recovery work | 72,009 | 32,004 | 288,022 | 13 |

The [raw results](./cursor-timings.json) compare `6d87076` with `9e6b826`. Private probes counted calls to LOOK and reference operations during parsing and expansion. Each `cursor_counts` row lists lookups, consecutive repeats, cursor retains and releases, then all list retains and releases. The scanner workload includes its ten imported modules. All builds read the same candidate sources.

Nine alternating samples after warmup put median parsing and expansion for 4,000 pairs at 0.920 ms, down from 1.495 ms. End-to-end check medians went from 7.395 to 6.783 ms on these pairs, 7.194 to 7.042 ms on 1,500 nested interpolations and 24.643 to 23.715 ms on the scanner graph.

Three runs of `python3 -B tools/bench.py --baseline /path/to/6d87076/build/arnie --baseline-names uppercase` gave 4,000-binding check medians of 6.812–6.993 ms against 7.275–7.547 ms and formatting medians of 8.660–8.960 ms against 9.078–9.305 ms. Peak check RSS ranged from 4,276,224 to 4,325,376 bytes against 4,308,992. Token storage peaked at 1,572,840 bytes in both builds. The measurements show no consistent peak memory saving.

Against v0.23.15, checking 4,000 bindings took 6.826 versus 3.320 ms, formatting took 8.763 versus 9.989 ms and peak check RSS was 4,227,072 versus 2,473,984 bytes. Checks at 1,000, 2,000 and 4,000 still warned. Next, measure the live token capacity and map storage during resolution and indexing, which took 1.645 ms on these pairs.

## Project indexing and local storage

Compare `ea4f3e1` with `103fd52`. On 4,000 binding pairs a private scanner probe counted nine complete walks of 40,005 tokens between project and body entry. Layout collection alone made four walks over all 40,000 tokens in the entry body, plus the five structural tokens per walk. Import checks, global resolution, signature collection, record sizing and implementation checks each walked the same list. One walk now builds ordered positions for these passes. Each pass still visits its own selected sites. Name resolution still checks every initializer.

| Workload | Reads before | After sharing layout sites | After sharing headings | Before check ms | After check ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| 4,000 binding pairs | 432,051 | 272,031 | 112,020 | 7.754 | 7.302 |
| 1,500 nested interpolations | 420,106 | 258,066 | 96,038 | 7.644 | 7.168 |
| Scanner and ten imported modules | 776,532 | 526,333 | 256,054 | 25.283 | 24.600 |

The [raw results](./index-timings.json) include `indexing` counts for all five builds. Reads count all indexed token accesses in this phase, including the work outside full walks. Peak counts track live runtime strings and byte buffers during the phase. On the 4,000-binding case, storing scope-local positions cut cumulative map requests from 675,904 to 544,896 bytes. Sharing declaration spellings cut peak live strings and byte buffers from 8,005 to 4,006. The scanner graph retained a peak of 1,641 in both builds. The table uses nine alternating CLI samples after warmup. All builds checked the same candidate sources.

Three runs of `python3 -B tools/bench.py --baseline /path/to/ea4f3e1/build/arnie --baseline-names uppercase` gave 4,000-binding check medians of 7.277–7.564 ms against 7.682–7.974 ms. Peak check RSS was 4,325,376 bytes against 4,587,520–4,603,904 bytes. Formatting took 9.125–9.338 ms against 9.575–9.710 ms.

Against v0.23.15 the 4,000-binding check took 7.706 versus 3.397 ms, formatting took 9.561 versus 10.279 ms and peak check RSS was 4,308,992 versus 2,473,984 bytes. Checks at 1,000, 2,000 and 4,000 bindings triggered warnings. The 500-binding case cleared the threshold in this run and warned in the preceding comparison.

Run `python3 -B tests/frontend_cost.py` after `make` to check indexed reads, scope payloads, retained spellings and diagnostics. Instrumented resolution and indexing fell from 2.062 to 1.618 ms. Parsing and expansion took 1.486 ms. Measure how often the parser checks the same token while consuming an already matched operand, alongside cursor ownership costs.

## Expression checking and formatter IO

Compare `df903d9` with `ab604cd` on Apple silicon. The [raw results](./expression-timings.json) include three paired runs against the previous candidate, one against v0.23.15, separate phase measurements and both compiler profiles. Reproduce the candidate comparison with `python3 -B tools/bench.py --baseline /path/to/df903d9/build/arnie --baseline-names uppercase`.

Across the three paired runs the 4,000-binding check took 7.690–7.811 ms against 7.866–8.054 ms. Formatting took 9.563–9.630 ms against 15.358–15.802 ms. Check RSS ranges overlapped. Against v0.23.15, formatting took 9.821 versus 10.053 ms and passed the timing threshold. All four checker sizes still warned. The largest check took 7.994 versus 3.377 ms and peak RSS was 4,603,904 versus 2,473,984 bytes.

Private host probes recorded CPU microseconds for rendering, comparison, validation setup and validation in `format_cpu_us`. Nine alternating samples after warmup gave median comparison costs of 3.593 ms on the previous compiler and 0.033 ms after block comparison. Rendering took 3.335 ms on that intermediate build (`fafe3e1`) and 1.495 ms once the driver used its exclusive temporary stream without locking each byte.

| Check workload | Before ms | After ms | Before body token lookups | After body token lookups |
| --- | ---: | ---: | ---: | ---: |
| 4,000 binding pairs | 8.021 | 7.869 | 152,006 | 72,006 |
| 1,500 arithmetic interpolations | 4.883 | 4.379 | 168,031 | 100,520 |
| 1,500 nested interpolations | 8.676 | 7.449 | 414,031 | 235,520 |
| Scanner and ten imported files | 26.073 | 24.899 | 598,341 | 378,263 |

The table uses nine alternating CLI samples after warmup and separate counters in private scanner translations. Each compiler checked the same candidate sources. The scanner probe supplied the root followed by every SYNTAX module file. The `sum` field counts calls to `TOKEN_KIND` after body entry. The token capacity probe tracks list payload bytes from allocation to final release, including spare slots. For the scanner graph, cumulative requests (`requests`) were 9,451,344 bytes and peak live capacity (`high`) was 4,619,928 bytes on both builds. Releasing the original lists after expansion cut capacity at body entry (`entry`) from 4,619,760 to 2,506,488 bytes. Both finished with zero live bytes. Process peak RSS still reached 7,290,880 bytes against 7,258,112 bytes.

Run `python3 -B tests/frontend_cost.py` after `make` for deterministic checks of indexed token reads, storage, profiles and formatter boundaries. On the binding workload, instrumented body checking and teardown took 1.048 ms, while project resolution and indexing took 2.100 ms. Measure repeated whole-project token walks in layout and signature indexing next, including how much of each walk visits function bodies.

## Token reads and interpolation

Compare `c0b44c5` and `f8073ff` on Apple silicon. On the 4,000-binding case the parser called `LOOK` 120,013 times, down from 176,013. Project resolution and indexing called `TOKEN_KIND` 64,006 times, down from 216,018. These counts come from counters inserted at function entry in private copies of the two scanner translations. The separate regression in `tests/frontend_cost.py` counts all indexed token reads in each phase, including direct span reads. Those totals fell from 272,020 to 160,018 in parsing and from 584,062 to 432,051 in resolution. No per-token cache was added.

[Raw paired measurements](./token-timings.json) contain three runs against the previous candidate and one against v0.23.15. Reproduce the former with `python3 -B tools/bench.py --baseline /path/to/c0b44c5/build/arnie --baseline-names uppercase`. Median check times over 4,000 bindings were 7.894–7.979 ms against 8.462–8.592 ms. Formatting overlapped at 15.376–15.838 ms against 15.701–16.046 ms. Peak check RSS rose slightly to 4,603,904–4,636,672 bytes from 4,554,752–4,571,136.

Separate workloads used nine alternating samples after warmup for each uninstrumented checker. Peak RSS is the median from separate `/usr/bin/time -l` runs. The phase samples in the artifact use an instrumented scanner. Each row names the next phase, followed by elapsed CPU milliseconds and request counts and bytes for other storage, strings, lists and maps.

| Workload | Before ms | After ms | Before peak bytes | After peak bytes |
| --- | ---: | ---: | ---: | ---: |
| 12,000 plain strings | 7.574 | 6.746 | 4,898,816 | 3,997,696 |
| 1,500 interpolated local reads | 4.100 | 3.994 | 3,080,192 | 3,080,192 |
| 1,500 arithmetic interpolations | 5.060 | 4.718 | 3,260,416 | 3,244,032 |
| 1,500 strings with nested interpolation | 9.071 | 8.646 | 3,883,008 | 3,866,624 |
| Candidate scanner root | 26.881 | 25.775 | 7,241,728 | 7,241,728 |

In the plain-string case the parse and expansion phase requested 104 cumulative bytes of list storage, down from 3,145,448. The arithmetic input printed `"case {X + 1}"` repeatedly with `X` bound to 1. The nested case combined a reference, a quoted interpolation and arithmetic. With nested strings, body checking still called `TOKEN_KIND` 414,031 times and took 3.465 ms. Measure repeated reads in the expression checker next, alongside storage retained by token lists.

Against v0.23.15, checks at 1,000, 2,000 and 4,000 bindings and formatting still triggered warnings. At 4,000 bindings the check took 8.206 versus 3.424 ms, formatting took 15.249 versus 9.930 ms and peak check RSS was 4,603,904 versus 2,473,984 bytes.

## Scanner and binding storage

A separate instrumented scanner counted storage requests by kind at the phase boundaries for 4,000 bindings. Compare `8afe711` with `a93eebf`. The body checker made 44 map backing requests for 262,720 bytes, down from 16,044 requests for 1,030,720 bytes. Both made 8,004 string allocations in that phase. The resolution phase made 15 list requests for 196,384 bytes, down from 8,015 for 484,384 bytes. It still made 8,038 string allocations and 168 map requests. The byte totals sum requests including growth. They do not measure peak resident memory.

| Instrumented phase | Before CPU ms | After CPU ms |
| --- | ---: | ---: |
| Input and scan | 1.193 | 1.057 |
| Spelling | 0.347 | 0.336 |
| Parse and expand | 1.688 | 1.701 |
| Resolve and index | 2.484 | 2.290 |
| Bodies and teardown | 1.507 | 1.283 |

Each phase median uses nine alternating samples after warmup. The separate probe records process CPU time at entry to target names, project parsing, project resolution and body checking, then on exit. The [raw measurements](./allocation-timings.json) include the next phase label and storage counts. For deterministic checks run `python3 -B tests/frontend_cost.py`. The keyword range index initially slowed a separate input with 1,500 interpolations from 4.759 to 5.317 ms. Sharing one index per command brought it to 4.117 ms.

Three runs of `python3 -B tools/bench.py --baseline /path/to/8afe711/build/arnie --baseline-names uppercase` used the uninstrumented executables. Each recorded nine alternating measured samples. At 4,000 bindings, check medians were 8.514–8.686 ms against 8.942–9.003 ms. Formatting took 15.310–15.952 ms against 16.123–16.487 ms. Peak check RSS ranges overlapped.

Against v0.23.15 all four checker sizes and formatting still triggered warnings. The 4,000-binding check took 8.645 versus 3.376 ms, formatting took 15.716 versus 9.968 ms and peak check RSS was 4,571,136 versus 2,473,984 bytes. The next profiling target is repeated token-kind lookup during resolution and parsing.

## Identifier reuse and body checking

At `5e6f7be`, resolution sliced 8,000 uppercase identifier spans on the 4,000-binding input. An isolated scanner experiment retained the original source and slice per span until body checking finished, matching on source identity and half-open offsets. All 8,000 spans were reused. With ordinary string layout the prototype retained 237,780 bytes of string objects plus 262,144 bytes for 8,192 index slots. These are requested bytes, excluding allocator overhead and the shared input. The separate ARC-instrumented run reduced total string allocations from 24,047 to 16,047 with no leaks. The prototype was discarded.

At `234644b`, without retaining a cache, the same workload also made 16,047 allocations with zero live strings at exit. The checker still slices the identifiers twice. It instead avoids constructing 4,000 guard keys for a scope without checked results and 4,000 temporary strings for integer tokens whose digit count guarantees they fit. Run `python3 -B tests/frontend_cost.py` to measure isolated increments and verify checked-error spans and integer boundaries.

Three paired runs used `python3 -B tools/bench.py --baseline /path/to/5e6f7be/build/arnie --baseline-names uppercase`. Each had nine measured samples after warmup. Checking took 8.908–8.994 ms against 9.070–9.281 ms. Formatting took 16.049–16.509 ms against 16.575–16.749 ms. Peak check RSS ranges overlapped.

Against v0.23.15 all four check sizes and formatting still triggered warnings. At 4,000 bindings the candidate took 8.845 ms to check and 15.965 ms to format against 3.353 and 9.964 ms. Peak check RSS was 4,636,672 versus 2,473,984 bytes. See [samples and host details](./body-timings.json). Next measure temporary map storage used when a single binding is handed from project binding to its enclosing scope.

## Local probe costs

In a separate scanner built with `ARNIE_ARC_STATS`, tally each string allocation by line, column and byte range between entry to `SYNTAX.PROJECT` and `SYNTAX.PROJECT_BODIES`. On the 4,000-binding input at `05de5d4`, the resolver made 8,000 identifier slices, 8,000 decimal hash strings and 4,000 qualified keys for an empty global table. With 38 other allocations the total was 20,038. At `407e480` ordinary resolution used 8,038 allocations, retaining the same 8,000 slices. Explicit statistics still allocated the 8,000 hash strings needed by its counted bucket traversal. The [scope example](./guide.html#inspect-local-scope) explains what the counter measures.

Three paired runs used `python3 -B tools/bench.py --baseline /path/to/05de5d4/build/arnie --baseline-names uppercase`. Each had nine alternating measured samples after warmup. Check medians fell to 9.221–9.384 ms from 9.755–9.861 ms at 4,000 bindings. Formatting took 16.436–16.776 ms against 16.890–17.310 ms. Peak check RSS was 4,554,752–4,587,520 bytes compared with 4,767,744–4,816,896.

The v0.23.15 comparison still flagged all four checker sizes and formatting. At 4,000 bindings the candidate took 9.187 ms to check and 16.680 ms to format against 3.402 and 9.894 ms. Peak check RSS was 4,587,520 versus 2,473,984 bytes. See [raw samples and host details](./probe-timings.json). The next experiment should measure the cost of repeatedly slicing the same identifiers in resolution and body checking, including memory retained by any shared representation.

## Project resolution and formatting

At `03a27ca`, on the 4,000-binding program, scanner ARC allocations from project entry to body checking fell from 28,038 to 20,038. A separate driver observer recorded 18 formatter allocation requests for 835 bytes, down from 48,018 for 4,032,835 bytes. Those counts exclude the scanner that validates the formatted result. Run `python3 -B tests/frontend_cost.py` after building to check growth in both phases.

Three paired runs against `5b44ef1` used `python3 -B tools/bench.py --baseline /path/to/5b44ef1/build/arnie --baseline-names uppercase`. Each measured nine alternating samples after warmup. The 4,000-binding check medians were 9.892–10.112 ms against 10.367–10.537 ms. Formatting took 17.148–17.662 ms against 19.212–19.685 ms. Peak check RSS ranges overlapped. [Download the measurements and host details](./frontend-timings.json).

Against v0.23.15 the four check sizes and formatting still triggered warnings. Checking 4,000 bindings took 9.789 versus 3.369 ms. Formatting took 17.621 versus 9.916 ms. Peak check RSS was 4,784,128 versus 2,473,984 bytes. The next experiment should count temporary hash keys during local probes and separate those costs from identifier decoding.

## Uppercase name validation

At `35ef6cb` the 4,000-binding check made 44,047 scanner ARC allocations, down from 60,047 at `7b3152d`. The phase observer found two scans of the same tokens, each allocating 8,000 strings. The new implementation checks original byte ranges once on this input. Run `python3 -B tests/spelling_cost.py` after building for the allocation and interpolation controls.

Three paired runs used `python3 -B tools/bench.py --baseline /path/to/7b3152d/build/arnie --baseline-names uppercase`. Each included nine alternating measured samples after warmup. Checking took 10.224–10.473 ms against 10.752–11.070 ms. Formatting took 18.920–19.095 ms against 19.542–19.671 ms. See [all samples and machine metadata](./spelling-timings.json).

The separate v0.23.15 comparison still flagged all four checker sizes and formatting. Checking took 10.437 versus 3.428 ms at 4,000 bindings. Formatting took 19.293 versus 10.271 ms. Peak check RSS was 4,767,744 versus 2,473,984 bytes. Allocation reductions have not resolved the peak memory gap. The next profiling target is project resolution, which still accounts for 28,038 allocations before body checking on this input.

## Reproduce a measurement

Run from the repository root with a recent Python 3 and a C17 host compiler.

```sh
make verify
make bench
make bench BASELINE=/absolute/path/to/previous/arnie
```

Read build/performance.json. The local Mac release check attaches its measured JSON to the GitHub release. It builds a tagged reference and the candidate on one host. The report includes compiler hashes, OS and architecture, C toolchain, individual samples, medians, median absolute deviations (MAD), executable sizes and generated C bytes. Peak RSS comes from a separate child process per measured command. RSS includes process startup and platform accounting overhead.

### Workloads and initial review budgets

| Workload | What to watch |
|---|---|
| Check 500, 1,000, 2,000 and 4,000 active bindings | Target less than 2.4× elapsed time for the last doubling. Keep all names alive and read them in declaration order. |
| Check formatting on 4,000 bindings | Include validation. Never change files or silently drop comments. |
| Native build | Include C emission and the system compiler. Compare generated bytes and binary size separately. |
| Run a 3,000,000-step integer recurrence | Include process startup. Require the exact independent Python answer and empty stderr. Avoid overflow and floating-point ambiguity. |
| Memory | Record peak resident bytes for the large check and native execution. Investigate a repeatable rise over 15% with at least 1 MiB absolute growth. |

The harness warms up once and alternates execution order over nine timed samples. A time increase must exceed all three thresholds to trigger a review warning: 15% of baseline, 1 ms, and four times the sum of both MADs. These thresholds are initial engineering choices. Investigate the raw data on an idle machine, repeating the paired benchmark three times before accepting a regression. Timing warnings are advisory on the Mac. An unexpected result, process failure, timeout, unstable C output or missing report blocks publication. Nine samples do not support a tail-latency claim.

## 0.3.1 local lookup measurement

On Darwin arm64 with Apple Clang 21.0.0 and `-O2`, the paired 4,000-binding check produced these elapsed times in milliseconds. Each row lists its nine samples in collection order. Execution order alternated between rounds.

| Compiler | Samples (ms) | Median (ms) |
|---|---|---:|
| 0.3.0 | 24.6085, 22.7609, 22.5605, 23.3898, 23.7040, 24.9419, 23.1593, 24.4610, 25.8779 | 23.7040 |
| 0.3.1 | 3.0863, 3.0057, 2.8852, 2.6815, 3.6614, 3.2828, 3.4792, 3.1285, 3.9670 | 3.1285 |

The median fell 86.8%. Doubling from 2,000 names (2.0962 ms) took 1.49× as long. A separate `--stats` check counted 5,784 comparisons (1.446 per binding) and zero emitted bytes. The harness validated output, reported no timing warnings and measured 1,213 generated C bytes for the native workload with either compiler. The measurement includes startup and combines both checker changes on one host. Different name distributions can produce longer collision chains.

## 0.3.2 diagnostic overhead

The paired 4,000-binding check on Darwin arm64 with Apple Clang 21.0.0 and `-O2` yielded these samples.

| Compiler | Samples (ms) | Median (ms) |
|---|---|---:|
| 0.3.1 | 2.9591, 2.731, 2.9057, 2.8168, 2.8895, 2.6298, 2.6416, 2.7737, 2.7437 | 2.7737 |
| 0.3.2 | 2.9624, 2.8205, 2.7804, 2.8109, 2.8943, 2.627, 2.6194, 2.5375, 2.7175 | 2.7804 |

The harness validated the outputs and reported no timing warnings. Both versions emitted 1,213 bytes of C for the native workload. This single run includes process startup and checks valid input. It does not measure the cost of rendering an error.

## 0.3.3 declaration storage

On Darwin arm64 with Apple Clang 21.0.0 and `-O2`, the paired benchmark reported no timing warnings. Checking 4,000 bindings took a median 2.8737 ms before and 2.8585 ms after. Both compilers emitted 1,213 C bytes for the native workload.

For the larger checks, write `tools.bench.names(n)` to a file and run each compiler with `check FILE`. Warm each once, then alternate order over nine rounds. Time each command including startup, with a fresh Python helper per invocation to collect child peak RSS. The table shows the largest RSS across those rounds. Success required empty output on both streams and exit zero. For the two larger inputs 0.3.2 stopped at local 4,097 with E008 and exit one. Those timings measure rejection and cannot establish a speedup.

| Bindings | Version | Result | Samples (ms) | Median (ms) | Peak RSS (bytes) |
|---:|---|---|---|---:|---:|
| 1000 | 0.3.2 | OK | 1.9741, 2.1992, 2.5501, 2.4692, 2.3497, 2.3651, 2.091, 2.473, 2.4019 | 2.3651 | 1654784 |
| 1000 | 0.3.3 | OK | 2.1944, 2.3533, 2.1646, 2.1079, 2.1587, 2.2585, 2.4251, 2.4221, 2.3329 | 2.2585 | 1736704 |
| 10000 | 0.3.2 | E008 | 3.5744, 3.6739, 3.482, 3.4126, 3.6159, 3.5019, 3.4939, 3.4264, 3.549 | 3.5019 | 2015232 |
| 10000 | 0.3.3 | OK | 5.2909, 5.65, 5.2233, 5.3144, 5.482, 5.5733, 5.4544, 5.5563, 5.4765 | 5.4765 | 4685824 |
| 50000 | 0.3.2 | E008 | 7.7644, 7.8233, 7.7743, 7.5609, 8.1688, 8.0522, 8.119, 7.7275, 7.9073 | 7.8233 | 2015232 |
| 50000 | 0.3.3 | OK | 20.2538, 19.1385, 19.085, 18.7239, 18.7251, 19.0459, 18.9695, 19.0847, 19.3532 | 19.0847 | 12566528 |

The measurements cover simple names read in declaration order on one host. They exclude native compilation and do not predict memory for other declaration mixes.

## 0.3.4 formatter preview

On Darwin 27.3.0 arm64 with Apple Clang 21.0.0 and `-O2`, the paired benchmark reported no warnings and both compilers generated 1,213 C bytes for the native workload.

For preview, write `tools.bench.names(4000)` to a file. Run `fmt FILE --stdout` with both versions and pipe the same bytes into `fmt - --stdout` with 0.3.4. Warm each once, then reverse the order each round for 40 rounds. Time Python subprocess calls including startup and captured output. Require exit zero, empty stderr, identical stdout and unchanged input. The sample p95 is the 38th smallest time. Measure peak RSS separately with one `/usr/bin/time -l` invocation per command.

| Version and input | Median (ms) | p95 (ms) | Peak RSS (bytes) |
|---|---:|---:|---:|
| 0.3.3 file | 11.2246 | 11.579 | 2162688 |
| 0.3.4 file | 8.3762 | 8.7882 | 2129920 |
| 0.3.4 stdin | 8.4624 | 8.7631 | 2146304 |

Samples in milliseconds, in collection order for each command.

- **0.3.3 file** 11.5119, 11.499, 10.7301, 11.7856, 11.14, 11.5083, 11.1684, 11.073, 11.5019, 11.1445, 11.4548, 11.0451, 10.6867, 11.0552, 11.4857, 10.5686, 11.2986, 10.9675, 11.325, 11.2973, 10.934, 11.284, 11.1019, 10.7345, 11.4609, 11.4316, 11.082, 11.4855, 10.5233, 10.7741, 11.6693, 10.9691, 11.3422, 11.579, 11.4171, 11.0553, 10.5723, 11.2807, 10.8227, 11.4599
- **0.3.4 file** 8.5467, 8.6922, 8.3852, 8.3925, 8.1675, 8.1633, 8.1198, 8.602, 8.3914, 8.2375, 9.1277, 8.5999, 8.1824, 7.9023, 8.2426, 8.2251, 8.0766, 8.1012, 8.324, 8.731, 8.334, 8.7882, 8.3931, 8.6566, 8.286, 8.6948, 8.3994, 8.1374, 8.1929, 8.633, 8.2798, 8.595, 8.0027, 8.4448, 8.3672, 8.4229, 7.9254, 8.2103, 8.7957, 8.7807
- **0.3.4 stdin** 8.7631, 8.8038, 8.423, 8.6376, 8.441, 8.4766, 8.2821, 8.4562, 8.7252, 8.6752, 8.008, 8.6466, 8.1203, 8.1901, 8.5883, 8.8029, 8.2407, 8.0634, 8.6959, 8.3623, 8.2215, 8.5382, 8.6768, 8.1445, 8.5876, 8.3482, 8.2177, 8.6541, 8.6656, 7.8106, 8.3351, 8.7405, 8.7035, 8.4285, 8.4685, 7.9737, 8.0623, 8.7598, 8.2311, 8.7386

These samples cover one host and one canonical input. The p95 is sensitive to scheduling and the RSS samples include startup. File preview combines the effects of skipping C emission and removing the second input read. Version 0.3.3 had no stdin preview.

## 0.4.0 enum compiler checks

On Darwin 27.3.0 arm64 with Apple Clang 21.0.0 and `-O2`, `/usr/bin/time -p make verify` took 4.50 seconds of wall time with the compiler already built at 9b4057b. This single run includes the enum round trip, diagnostic tests and native examples.

The paired command `make bench BASELINE=/absolute/path/to/0.3.4/arnie` validated all outputs and reported no timing warnings. Both versions emitted 1,213 bytes of C for the integer workload. These medians cover nine samples per version on one host and include process startup. The benchmark uses existing programs without enums, so it cannot measure enum construction or equality costs.

| Workload | 0.3.4 median (ms) | 0.4.0 median (ms) |
|---|---:|---:|
| Check 4,000 bindings | 2.9764 | 3.0086 |
| Format check 4,000 bindings | 8.2838 | 8.3261 |
| Native build | 35.3931 | 35.6127 |
| Run integer recurrence | 10.2774 | 10.3648 |

## 0.4.1 enum layout

On Darwin 27.3.0 arm64 with Apple Clang 21.0.0 and `-O2`, `/usr/bin/time -p make verify` took 4.75 seconds wall time in one run with the compiler already built at 4b836ea.

Emit `examples/layout.arn` with each compiler and measure `sizeof(Enum0)`, `sizeof(Enum1)` and `sizeof(((Enum1*)0)->data.a3)` in that C translation unit. Light shrank from 8 to 1 byte. Reply remained 24 bytes because Pair still sets the union size. Its Flags member shrank from 16 to 2 bytes. Both programs printed AFFIRMATIVE twice. The milestone test also checks offsets and alignment against C17 on this host. These sizes are private implementation details.

The paired benchmark validated output and reported no warnings. Both versions emitted 1,213 bytes of C for the native workload. The 4,000-binding checks took the following times including startup.

| Compiler | Samples (ms) | Median (ms) |
|---|---|---:|
| 0.4.0 | 2.5852, 2.734, 2.9029, 2.8357, 2.6643, 2.6895, 2.711, 2.977, 2.865 | 2.734 |
| 0.4.1 | 3.0611, 2.638, 2.651, 2.4959, 2.6787, 2.675, 2.6879, 2.7693, 2.9274 | 2.6787 |

These timings cover programs without enums and cannot establish a speedup for enum operations.

## 0.5.0 exhaustive matching

On Darwin arm64 with Apple Clang 21.0.0, one run of `/usr/bin/time -p make sanitize` took 7.45 seconds and the following `/usr/bin/time -p make verify` took 5.35 seconds including the rebuild. Revision 0798912 checks both unit and payload arms, malformed matches, control flow, scope and formatting.

The paired benchmark against 0.4.1 validated all outputs and reported no warnings. Both compilers emitted 1,213 C bytes for the native workload and used 2,129,920 peak resident bytes checking 4,000 bindings. Medians include startup over nine alternating rounds with `-O2`. These workloads contain no matches and cannot estimate dispatch cost.

| Workload | 0.4.1 median (ms) | 0.5.0 median (ms) |
|---|---:|---:|
| Check 4,000 bindings | 2.9519 | 2.9365 |
| Format check 4,000 bindings | 8.1600 | 8.2979 |
| Native build | 35.1496 | 34.9295 |
| Run integer recurrence | 10.1820 | 10.1582 |

## 0.5.1 match dispatch

On Darwin arm64 with Apple Clang 21.0.0, one timed run at 8dc1083 took 11.70 s for `make sanitize` and 6.49 s for the following `make verify` including rebuild. The paired benchmark against 0.5.0 validated outputs and reported no warnings. The 4,000-binding check median went from 2.7421 to 2.7487 ms and native build from 34.7220 to 34.7204 ms. Both emitted 1,213 C bytes for that workload without matches.

Run `python3 tests/dispatch.py /path/to/0.5.0/arnie build/arnie` three times. Each executable prints the result for every tag, then a checksum over 2,097,152 cyclic reads of a volatile tag. Python checks against a table in declaration order while source arms appear in reverse order. Each pair below gives 0.5.0 then 0.5.1. C sizes cover the original translation. Executable sizes include a replacement C main calling the generated function directly. Each timing is the median in milliseconds of nine alternating rounds after warmup, including startup and output capture.

| Tags | Flags | C bytes | Executable bytes | Run 1 | Run 2 | Run 3 |
|---:|---|---|---|---|---|---|
| 2 | -O0 | 1238 / 1275 | 33448 / 33480 | 4.191 / 5.056 | 3.881 / 4.375 | 4.112 / 4.808 |
| 2 | -O2 | 1238 / 1275 | 33432 / 33464 | 2.579 / 2.691 | 1.944 / 1.944 | 2.057 / 2.175 |
| 16 | -O0 | 1986 / 1895 | 33448 / 33480 | 8.03 / 4.927 | 7.74 / 4.749 | 8.272 / 5.084 |
| 16 | -O2 | 1986 / 1895 | 33432 / 33464 | 2.693 / 2.546 | 1.956 / 1.905 | 2.151 / 2.101 |
| 128 | -O0 | 8196 / 7095 | 33448 / 33480 | 34.733 / 5.472 | 34.94 / 5.549 | 33.786 / 5.355 |
| 128 | -O2 | 8196 / 7095 | 33448 / 33480 | 4.02 / 3.469 | 2.824 / 2.289 | 2.985 / 2.498 |

The two-tag switch cost 0.494–0.865 ms more at `-O0` across all three runs. A single comparison was already enough for the old two-arm match. The switch reduced elapsed time for 16 and 128 tags at that level. Native builds use `-O2`, where the two-tag medians tied or rose by at most 0.118 ms. The 128-tag medians fell in all three optimized runs. These samples include startup noise and predictable tag order on one host. They do not predict arbitrary arm bodies or compiler switch strategies.

First run samples in milliseconds, baseline followed by candidate.

- 2 tags, -O0, 0.5.0 8.994, 5.043, 5.091, 4.179, 4.191, 3.99, 3.892, 3.682, 4.202
- 2 tags, -O0, 0.5.1 8.746, 7.072, 5.285, 5.283, 4.902, 5.056, 4.786, 4.853, 4.56
- 2 tags, -O2, 0.5.0 5.849, 4.015, 3.478, 2.777, 2.579, 2.363, 2.256, 2.107, 2.151
- 2 tags, -O2, 0.5.1 5.422, 4.997, 3.084, 2.875, 2.691, 2.643, 2.366, 2.285, 2.298
- 16 tags, -O0, 0.5.0 16.524, 9.905, 9.197, 8.085, 7.895, 7.807, 7.67, 7.921, 8.03
- 16 tags, -O0, 0.5.1 7.401, 6.371, 5.119, 4.927, 5.053, 4.695, 4.621, 4.667, 4.739
- 16 tags, -O2, 0.5.0 6.306, 3.656, 3.793, 2.807, 2.693, 2.552, 2.512, 2.326, 2.261
- 16 tags, -O2, 0.5.1 5.496, 4.734, 3.113, 2.983, 2.546, 2.464, 2.389, 2.182, 2.0
- 128 tags, -O0, 0.5.0 46.153, 34.969, 34.956, 34.55, 34.735, 34.733, 34.665, 34.539, 34.669
- 128 tags, -O0, 0.5.1 5.643, 5.721, 5.504, 5.384, 5.496, 5.412, 5.427, 5.405, 5.472
- 128 tags, -O2, 0.5.0 8.322, 6.061, 5.012, 4.157, 4.02, 3.96, 3.88, 3.104, 3.1
- 128 tags, -O2, 0.5.1 6.983, 6.028, 3.619, 3.311, 3.408, 4.073, 2.794, 3.469, 2.408

## 0.6.0 optional values

On Darwin arm64 with Apple Clang 21.0.0, revision 4a82f1e took 11.30 s for `/usr/bin/time -p make sanitize` and 7.41 s for the subsequent `/usr/bin/time -p make verify` including rebuild. These single wall times include the sparse optional storage test.

`make bench BASELINE=/path/to/0.5.1/arnie` validated outputs and reported no timing warnings. Nine-round medians in milliseconds with `-O2` include process startup.

| Workload | 0.5.1 | 0.6.0 |
|---|---:|---:|
| Check 4,000 bindings | 2.8462 | 2.9986 |
| Format check 4,000 bindings | 8.0854 | 8.3850 |
| Native build | 35.2079 | 35.1758 |
| Integer recurrence | 10.2742 | 10.2652 |

The compiler grew from 71,320 to 88,184 bytes. Peak RSS checking 4,000 bindings rose from 2,129,920 to 2,162,688 bytes. Both emitted 1,213 bytes of C and a 33,432-byte executable for the integer workload, which uses no optionals.

For branch scaling, generate 10,000 live int locals x0 through x9999 initialized to 1, each immediately read via discard, then 1,000 adjacent branches testing AFFIRMATIVE and discarding 1. Time `check` after one warmup, reversing compiler order over nine rounds. Require success and empty output on both streams. Median elapsed times were 5.2577 ms for 0.5.1, 29.7027 ms for the initial implementation at 4cedc10 and 5.5795 ms after limiting snapshots to optional slots. Prepending an int? local initialized to 1 and read via discard gave 29.6528 and 5.4770 ms for the two optional implementations. Snapshot work still scales with the number of live optionals. These synthetic results cover one host.

## 0.6.1 optional proof locations

On Darwin 27.3.0 arm64 with Apple Clang 21.0.0, revision b872bb8 took 13.65 s for `/usr/bin/time -p make sanitize` and 7.57 s for the subsequent `/usr/bin/time -p make verify` including rebuild. These single runs include the 10,000-optionals test with 109 nested branches. At 7cc7ab6, storing full spans in each snapshot exhausted the 64 MiB budget on that test. Sharing spans by index restored the successful check.

At 95da401, `make bench BASELINE=/path/to/0.6.0/arnie` validated outputs without warnings. Median 4,000-binding check time went from 2.9590 to 3.0930 ms and peak RSS from 2,162,688 to 2,244,608 bytes. Native build medians were 35.0962 and 35.1355 ms. Both compilers emitted 1,213 C bytes.

Save the following as `build/diamonds.py` and run `python3 build/diamonds.py /path/to/0.6.0/arnie build/arnie`. Each of 1,000 adjacent branches proves presence on one edge, invalidates it with a compound assignment and rejoins before the next test. The checker visits each arm once. Both compilers built with `-O2` passed all checks with empty output.

```python
import statistics, subprocess, sys, time
from pathlib import Path

source = Path('build/diamonds.arn')
source.write_text("""IT'S SHOWTIME
    LIQUID METAL n: int? = 1
""" + """    WHAT IF THIS IS A DREAM n != NO CHANCE
        n += 1
    I GUESS NOT
        n = 1
""" * 1000 + """    WHAT IF THIS IS A DREAM n != NO CHANCE
        TALK TO THE HAND n
""")
samples = {a: [] for a in sys.argv[1:]}
for i in range(10):
    for a in list(samples)[::1 if i % 2 else -1]:
        start = time.perf_counter_ns()
        p = subprocess.run([a, "check", source], capture_output=True, check=True, timeout=10)
        elapsed = (time.perf_counter_ns() - start) / 1e6
        assert not p.stdout and not p.stderr
        if i:
            samples[a].append(round(elapsed, 4))
for a, times in samples.items():
    print(a, times, statistics.median(times))
```

| Compiler | Samples after warmup (ms) | Median (ms) |
|---|---|---:|
| 0.6.0 | 2.1850, 2.1787, 2.3263, 2.1393, 1.9863, 2.1035, 2.1989, 2.0895, 2.1192 | 2.1393 |
| 0.6.1 | 2.2634, 2.4109, 2.3407, 2.2284, 2.2438, 2.2756, 2.1465, 2.3423, 2.2517 | 2.2634 |

The median rose by 0.1241 ms. These alternating samples include startup and parsing on one host. They exercise one live optional and exclude diagnostic rendering. Snapshot cost grows with live optionals and nesting depth. The witness table retains capacity for the largest body.

## 0.7.0 multiple results

On Darwin arm64 with Apple Clang 21.0.0, one run at 7bb8908 took 11.00 s for `/usr/bin/time -p make sanitize` and 7.60 s for the following `/usr/bin/time -p make verify` including rebuild. These times include the one-million-step tail call, error-path diagnostics and native example checks.

At 02af206, `make bench BASELINE=/path/to/0.6.1/arnie` validated all outputs without warnings. The compiler grew from 88,312 to 104,872 bytes. Peak RSS for checking 4,000 bindings rose from 2,244,608 to 2,260,992 bytes. Both versions emitted 1,213 C bytes and a 33,432-byte native executable. These nine-round medians in milliseconds include startup with both compilers built at `-O2`. The integer workload has no multiple returns and cannot measure aggregate transfer costs.

| Workload | 0.6.1 | 0.7.0 |
|---|---:|---:|
| Check 4,000 bindings | 3.0094 | 3.1768 |
| Format check 4,000 bindings | 9.0355 | 8.7820 |
| Native build | 33.9488 | 33.4645 |
| Integer recurrence | 9.7912 | 9.8628 |

## 0.7.1 checked error locations

On Darwin arm64 with Apple Clang 21.0.0, one run at 18c7614 took 11.82 s for `/usr/bin/time -p make sanitize` and 7.87 s for the subsequent `/usr/bin/time -p make verify` including rebuild. The suite includes the CRLF location table and two-call native example.

At 25e1786, `make bench BASELINE=/path/to/0.7.0/arnie` validated outputs without warnings. Both compilers used `-O2` and emitted 1,213 C bytes and a 33,432-byte executable. Peak RSS checking 4,000 bindings went from 2,260,992 to 2,293,760 bytes. Nine alternating samples per version include process startup. These valid programs do not exercise error reporting. The results on one host cannot establish a speedup.

| Compiler | Check 4,000 bindings (ms) | Median (ms) |
|---|---|---:|
| 0.7.0 | 2.9101, 3.1255, 2.9068, 3.1862, 3.1476, 3.1018, 3.152, 3.4773, 3.3365 | 3.1476 |
| 0.7.1 | 2.9974, 2.9097, 2.9670, 2.9417, 2.9129, 2.8755, 3.2443, 3.1934, 3.2281 | 2.9670 |

Format check medians were 8.5485 and 8.4603 ms, native build 33.6764 and 33.3923 ms, and integer recurrence 9.6536 and 9.7349 ms, respectively.

## 0.7.2 native test runner

On Darwin arm64 with Apple Clang 21.0.0, one run at 4036b54 took 11.81 seconds for `/usr/bin/time -p make sanitize` and 8.37 seconds for the subsequent `/usr/bin/time -p make verify` including rebuild. Both passed the milestone scripts and 31 Python tests.

At d8cd306, `make bench BASELINE=/path/to/0.7.1/arnie` validated all outputs with no warnings. Both compilers used `-O2`, reached 2,293,760 peak resident bytes checking 4,000 bindings and generated 1,213 C bytes for the integer workload.

| Compiler | Check 4,000 bindings (ms) | Median (ms) |
|---|---|---:|
| 0.7.1 | 3.0349, 2.8729, 2.8132, 2.8715, 2.7508, 2.9877, 2.9502, 2.8623, 2.7528 | 2.8715 |
| 0.7.2 | 2.9968, 2.924, 2.9897, 2.8215, 2.9902, 3.0693, 2.8637, 2.9628, 2.8687 | 2.9628 |

Time `build/arnie test examples/testing.arn --json` using Python subprocess with captured output after one warmup. Require exit zero, empty stderr, both named cases passing in order and only the second printing checking zero followed by LF. At 4036b54 nine runs took 72.4160, 70.1642, 67.5055, 71.5952, 68.8488, 69.7547, 70.9885, 71.7948 and 70.1966 ms (median 70.1966). These measurements include compilation and two child processes on one host. Version 0.7.1 lacks a test command. The paired checker workload has no tests and cannot predict suite scaling.

## 0.7.3 native benchmarks

On Darwin arm64 with Apple Clang 21.0.0 at 065bd7c, one run of `/usr/bin/time -p make sanitize` took 12.60 seconds and the following `/usr/bin/time -p make verify` took 9.15 seconds including rebuild. Both passed all 32 Python tests including mixed-suite isolation.

At 16e1939, `make bench BASELINE=/path/to/0.7.2/arnie` validated outputs and reported no warnings. Both compilers used `-O2`, emitted 1,213 C bytes for the integer workload and reached 2,293,760 peak resident bytes checking 4,000 bindings. The nine alternating rounds include startup.

| Compiler | Check 4,000 bindings (ms) | Median (ms) |
|---|---|---:|
| 0.7.2 | 2.9492, 2.8092, 3.0033, 2.9677, 3.0219, 2.9629, 2.8297, 3.1191, 2.7578 | 2.9629 |
| 0.7.3 | 2.7703, 3.0153, 2.9992, 3.0166, 2.8710, 3.0541, 3.0087, 2.8753, 2.9124 | 2.9992 |

Run `build/arnie bench examples/benchmark.arn --json`. After two warmup batches the nine samples in nanoseconds were 33000, 33000, 32000, 33000, 33000, 32000, 33000, 33000, 33000. The median was 33000 ns per 64 calls and MAD was zero. The last checksum was 499500 across 576 measured operations. The regression script checks this sum and recomputes median and MAD in Python. These timings exclude compilation and startup. Clock granularity can hide variation. Version 0.7.2 lacks the bench command and the paired checker workload cannot measure benchmark overhead.

## 0.8.0 owned strings

On Darwin arm64 with Apple Clang 21.0.0 at bc71b54, one run of `/usr/bin/time -p make sanitize` took 13.44 seconds and the following `/usr/bin/time -p make verify` took 10.22 seconds including rebuild. Both suites include 32 Python tests. The two ARC scripts also compile generated C with AddressSanitizer and UndefinedBehaviorSanitizer.

Run `sh tests/milestones/0.8.0.sh "$PWD/build/arnie"` for three runs of 1,001 concatenations. Each ended with zero live heap strings and printed Hi! once. Run `sh tests/arc.sh` for 100,001 tail swaps, ordered argument evaluation, optional enum replacement, and a free trace that checks inner strings are freed before outer strings on loop exit.

At 7571425, `make bench BASELINE=/path/to/0.7.3/arnie` validated all outputs with no warnings. The nine alternating rounds include startup with both compilers built at `-O2`.

| Compiler | Check 4,000 bindings (ms) | Median (ms) |
|---|---|---:|
| 0.7.3 | 2.9795, 3.1805, 3.1128, 3.0679, 3.2156, 3.4976, 3.6483, 3.2651, 3.2153 | 3.2153 |
| 0.8.0 | 3.2470, 3.1880, 3.1554, 3.0151, 3.2164, 3.3014, 3.4452, 3.3487, 3.2446 | 3.2446 |

The compiler grew from 105,224 to 121,912 bytes. Emitting the string runtime even for the integer workload increased generated C from 1,213 to 2,094 bytes. Both optimized executables occupied 33,432 bytes. Native build medians were 35.4032 and 35.6332 ms. Peak checker RSS remained 2,293,760 bytes. These workloads do not measure string throughput. The allocation counts cover short strings on one host.

## 0.8.1 ARC accounting

On Darwin arm64 with Apple Clang 21.0.0, one run at 8cfc651 took 19.21 s for `/usr/bin/time -p make sanitize` and 10.08 s for the following `/usr/bin/time -p make verify` including rebuild. Both passed 32 Python tests. The sanitized generated C in `sh tests/accounting.sh` removed the oldest of three strings and reported both remaining source ranges with 68 and 69 bytes, 137 total.

At e7043f4, `make bench BASELINE=/path/to/0.8.0/arnie` validated output with no warnings. Both compilers used `-O2`. Generated integer workload C grew from 2,094 to 3,775 bytes including conditional instrumentation. Both executables occupied 33,432 bytes. Peak checker RSS rose from 2,293,760 to 2,310,144 bytes. Native build medians were 32.8174 and 32.8074 ms.

| Compiler | Check 4,000 bindings (ms) | Median (ms) |
|---|---|---:|
| 0.8.0 | 2.8102, 2.9678, 2.8236, 2.8661, 2.8215, 2.7447, 2.8796, 2.8088, 2.9750 | 2.8236 |
| 0.8.1 | 2.8597, 2.9253, 2.9750, 2.9489, 2.8659, 2.8960, 2.9405, 2.6392, 2.9673 | 2.9253 |

Compile the guide's accounting example at `-O2` with and without `-DARNIE_ARC_STATS`. Warm each once and alternate order for nine Python subprocess rounds capturing both streams. Both printed ab twice. Only the instrumented program reported one allocation, 20,006 retains, 20,007 releases and zero live objects or bytes. The milestone script also checks zero allocations across 10,000 scalar iterations.

| Mode | Samples (ms) | Median (ms) |
|---|---|---:|
| Plain | 3.1751, 1.9676, 2.0755, 1.8510, 1.8170, 1.9352, 1.7137, 1.5392, 1.5769 | 1.8510 |
| Instrumented | 2.8842, 2.3786, 2.2400, 2.0245, 1.6819, 1.7747, 1.5995, 1.6042, 1.4066 | 1.7747 |

The samples include startup and vary substantially on this one host. This tiny workload cannot establish a speedup or predict overhead for many simultaneous strings.

## 0.8.2 · String interpolation

At 682ecd6 on Darwin arm64 with Apple Clang 21.0.0, one run of `/usr/bin/time -p make sanitize` took 15.11 s. The following `/usr/bin/time -p make verify` took 10.62 s including rebuild. Both passed 32 Python tests and the shell suite, including nested ARC and short-circuit checks under ASan and UBSan.

Run `sh tests/milestones/0.8.2.sh "$PWD/build/arnie"`. The probe sums the lengths passed to generated memcpy calls and checks one allocation, zero live objects and the exact UTF-8 output. Apple headers already define memcpy, so Clang warns when this test replaces the macro. For 0.8.1 use the same probe on emitted C for a loop starting with an empty mutable string and appending `"é"` via string.concat once per iteration. Print the result after the loop. Both versions produced the expected repeated character and LF with zero live objects.

| Parts | 0.8.1 append allocations | Bytes copied | 0.8.2 interpolation allocations | Bytes copied |
|---:|---:|---:|---:|---:|
| 10 | 10 | 120 | 1 | 20 |
| 100 | 100 | 10,200 | 1 | 200 |
| 1,000 | 1,000 | 1,002,000 | 1 | 2,000 |

The old loop copies the growing prefix and a terminator each time. The builder copies each payload once and writes its terminator directly. These counts exclude length scans, stack scratch space and formatting. Version 0.8.1 rejected interpolation, so this compares two ways of producing the same output.

`make bench BASELINE=/path/to/0.8.1/arnie` validated all outputs with no timing warnings. Both compilers used `-O2`. The 4,000-binding check reached 2,310,144 bytes peak RSS for both. Native build medians were 35.7687 and 35.8061 ms. Generated C grew from 3,775 to 4,051 bytes while native executables remained 33,432 bytes. These alternating samples include startup and exercise no interpolation.

| Compiler | Check 4,000 bindings (ms) | Median (ms) |
|---|---|---:|
| 0.8.1 | 3.2288, 3.1181, 3.0170, 3.0247, 2.9410, 3.1427, 3.1431, 3.1768, 3.2883 | 3.1427 |
| 0.8.2 | 3.0525, 3.1008, 2.9687, 3.2576, 2.7666, 2.9575, 2.9454, 2.8546, 3.1003 | 2.9687 |

## 0.9.0 · Bytes and UTF-8

On Darwin arm64 with Apple Clang 21.0.0 at a2a2d7e, one run of `/usr/bin/time -p make sanitize` took 17.85 seconds. The subsequent `/usr/bin/time -p make verify` took 14.42 seconds including rebuild. Both passed 33 Python tests and the shell suite. The existing interpolation probe triggers a Clang warning when replacing Apple's memcpy macro.

Run `sh tests/bytes.sh` for a generated program compiled with ASan, UBSan and ARC counters. It printed an embedded zero followed by é, 🦋 and x, then reported zero live objects and bytes on completion. It also checks malformed encodings, decimal boundaries, slice evaluation order and runtime errors. The JSON runner test checks the failing call's exact byte range and output from the next case.

At 86ae2c3, `make bench BASELINE=/path/to/0.8.2/arnie` validated all outputs and reported no timing warnings. Both compilers used `-O2`. Peak RSS for 4,000 bindings remained 2,310,144 bytes. Native build medians were 33.9226 and 34.3626 ms. Emitting the new runtime increased generated C from 4,051 to 7,241 bytes while both native executables occupied 33,432 bytes. These alternating timings include startup on one host. The integer workload does not measure UTF-8 throughput.

| Compiler | Check 4,000 bindings (ms) | Median (ms) |
|---|---|---:|
| 0.8.2 | 2.9159, 3.1176, 3.1501, 2.9996, 3.0725, 3.2668, 3.0939, 3.1757, 2.9380 | 3.0939 |
| 0.9.0 | 3.0690, 3.3297, 3.1173, 3.2557, 3.1450, 2.9514, 3.2398, 3.1016, 3.3238 | 3.1450 |

## 0.9.1 · Checked binary64 arithmetic

On Darwin arm64 with Apple Clang 21.0.0 at 5119cf1, one run of `/usr/bin/time -p make sanitize` took 20.37 s. The following `/usr/bin/time -p make verify` took 12.61 s including rebuild. Both ran 33 Python tests and the shell suite. The existing interpolation probe redefines Apple's memcpy macro and generates a warning.

Run `sh tests/floats.sh` to check signed zero, NaN, infinities, bounds, separate rounding of multiplication and subtraction, and generated C under sanitizers. Python supplies reference values including the smallest subnormal and a halfway decimal. Both C and fr_FR.UTF-8 environments produced identical generated C and native output.

At a2125a0, `make bench BASELINE=/path/to/0.9.0/arnie` validated outputs without timing warnings. Both compilers used `-O2` and reached 2,310,144 bytes peak RSS checking 4,000 names. Native build medians went from 34.1208 to 34.8452 ms. The shared runtime increased emitted C from 7,241 to 8,204 bytes. Both native executables occupied 33,432 bytes. These alternating rounds include startup on one host. The integer workload cannot measure floating-point throughput.

| Compiler | Check 4,000 bindings (ms) | Median (ms) |
|---|---|---:|
| 0.9.0 | 3.0486, 2.8201, 3.0562, 2.9269, 3.0353, 2.8435, 2.9235, 3.028, 3.2104 | 3.0280 |
| 0.9.1 | 2.9108, 2.9746, 3.1596, 3.1126, 2.9985, 3.161, 2.9583, 2.9426, 3.0703 | 2.9985 |

## 0.10.0 · Lists and iteration

On Darwin arm64 with Apple Clang 21.0.0 at 8656dae, one run of `/usr/bin/time -p make sanitize` took 19.63 seconds. The following `/usr/bin/time -p make verify` took 13.68 seconds including rebuild. Both ran the shell suite and 33 Python tests. Clang warned about the existing interpolation probe redefining Apple's memcpy macro.

Run `sh tests/lists.sh`. Generated C under AddressSanitizer and UndefinedBehaviorSanitizer grew a list to 20,000 strings, traversed the snapshot after reassignment and verified divergent appends from the same prefix. The string counters reported zero live objects and bytes. A separate sanitized program made 100,000 direct tail jumps, then returned a list with 100000 and 1 at its endpoints. These checks validate results and lifetimes. The counters exclude backing buffers.

At 34e10d9, `make bench BASELINE=/path/to/0.9.1/arnie` validated outputs without timing warnings. Both compilers used `-O2`, emitted 8,204 C bytes for the integer workload and produced 33,432-byte executables. Native build medians went from 35.5300 to 35.6347 ms. Peak checker RSS rose from 2,310,144 to 2,326,528 bytes. These alternating samples include startup on one host and do not measure list throughput.

| Compiler | Check 4,000 bindings (ms) | Median (ms) |
|---|---|---:|
| 0.9.1 | 3.1658, 3.2434, 2.8721, 3.0864, 3.3718, 3.0934, 3.1431, 3.0178, 3.2320 | 3.1431 |
| 0.10.0 | 3.3845, 3.2655, 3.2381, 3.2013, 3.2293, 3.2997, 3.2850, 3.4618, 3.2247 | 3.2655 |

## 0.10.1 · Unique list storage reuse

On Darwin 27.3.0 arm64 with Apple Clang 21.0.0 at a172ea1, one run of `/usr/bin/time -p make sanitize` took 20.25 seconds. The following `/usr/bin/time -p make verify` took 15.01 seconds including rebuild. Both passed the shell suite and 33 Python tests. Clang warned about the existing interpolation probe redefining memcpy.

At dec7d2b, `make bench BASELINE=/path/to/0.10.0/arnie` validated outputs without timing warnings. Both compilers used `-O2`, reached 2,326,528 peak resident bytes checking 4,000 bindings and emitted 8,204 C bytes for the integer workload. The checker median went from 3.0587 to 3.1174 ms and native build from 35.6787 to 35.7411 ms.

Run `python3 -B tests/list_growth.py /path/to/0.10.0/arnie build/arnie`. Both variants build 100,000 integers and verify the sum, length and last value of the original list. The shared variant also retains that list across one append and verifies the new last value. Each row gives nine alternating samples after warmup at `-O2`. Peak RSS comes from a separate run. A separate probe sums explicit prefix copies in list_copy for both versions.

| Variant | Compiler | Samples (ms) | Median (ms) | Peak RSS (bytes) | Explicit copies (bytes) |
|---|---|---|---:|---:|---:|
| Growth | 0.10.0 | 5.782, 4.278, 3.9432, 3.2059, 2.7407, 2.5378, 2.1817, 2.2068, 2.2167 | 2.7407 | 3325952 | 1048432 |
| Growth | 0.10.1 | 5.0561, 4.4345, 3.414, 2.9685, 2.5925, 2.5151, 2.2565, 2.1213, 1.9874 | 2.5925 | 2359296 | 0 |
| Shared | 0.10.0 | 6.1733, 4.4619, 3.5864, 2.9145, 2.5928, 2.2154, 2.295, 1.9311, 1.8857 | 2.5928 | 3325952 | 1048432 |
| Shared | 0.10.1 | 5.0635, 5.4425, 3.4298, 3.0163, 2.4739, 2.4427, 2.241, 2.1109, 1.8801 | 2.4739 | 3178496 | 800000 |

Growth used 17 capacity changes. The shared append used spare capacity in 0.10.0. It now costs one extra allocation and 800,000 copied bytes. Repeated shared appends can therefore be more expensive. Counts exclude any moves inside realloc. Timings include process startup on one host and trend downward in both runs, so these medians cannot establish a speedup.

## 0.11.0 · Maps and symbol lookup

On Darwin 27.3.0 arm64 with Apple Clang 21.0.0, one run of `/usr/bin/time -p make sanitize` at 9e17203 took 21.53 seconds. The following `/usr/bin/time -p make verify` took 16.61 seconds including rebuild. Both passed the shell suite and 33 Python tests. Clang warned about the existing interpolation probe redefining memcpy.

Run `sh tests/maps.sh` for generated C built with AddressSanitizer and UndefinedBehaviorSanitizer. The test checked 1,000 lookups after growth and an aliased insertion, stable traversal across a replacement and reassignment, and retrieval of a managed string from a temporary map using an embedded NUL key. ARC reported zero live strings and bytes. Counters exclude the table allocations.

At b07bf2e, `make bench BASELINE=/path/to/0.10.1/arnie` validated all outputs without timing warnings. Both compilers used `-O2`, reached 2,326,528 peak resident bytes checking 4,000 bindings and emitted 8,204 C bytes for the integer workload. Native build medians went from 36.1747 to 35.9993 ms. These alternating samples include startup on one host. The paired workloads do not use maps and cannot measure lookup cost.

| Compiler | Check 4,000 bindings (ms) | Median (ms) |
|---|---|---:|
| 0.10.1 | 3.2292, 3.2119, 3.0136, 3.269, 2.9394, 2.9983, 3.1895, 3.0738, 2.9789 | 3.0738 |
| 0.11.0 | 3.3258, 3.1732, 3.1572, 3.3888, 3.1571, 3.2643, 3.0759, 3.2225, 3.1555 | 3.1732 |

## 0.11.1 · Map growth and deletion

On Darwin 27.3.0 arm64 with Apple Clang 21.0.0 at 2136a46, one run of `/usr/bin/time -p make sanitize` took 23.01 seconds. The following `/usr/bin/time -p make verify` took 27.54 seconds including rebuild. Both passed the shell suite and 33 Python tests. Clang warned about the existing interpolation probe redefining memcpy.

At 797c57a, `make bench BASELINE=/path/to/0.11.0/arnie` validated outputs with no warnings. The 4,000-binding check median rose from 3.4299 to 3.4958 ms. Native build medians were 38.2330 and 38.0887 ms. Both emitted 8,204 C bytes for the integer workload.

Run `python3 tests/map_pair.py /path/to/0.11.0/arnie build/arnie`. Each native program inserts decimal string keys and verifies the count of matching lookups during iteration. These nine alternating samples at `-O2` after warmup include startup. They cannot establish a speedup. The previous compiler lacks deletion.

| Keys | Version | Samples (ms) | Median (ms) |
|---:|---|---|---:|
| 1000 | 0.11.0 | 2.3035, 1.556, 1.4386, 1.6558, 1.7289, 1.585, 1.4748, 1.4643, 1.8168 | 1.585 |
| 1000 | 0.11.1 | 1.8984, 1.745, 1.4381, 1.6722, 1.5206, 1.4733, 1.5909, 1.3706, 1.6633 | 1.5909 |
| 10000 | 0.11.0 | 2.9922, 2.4819, 2.5974, 2.5543, 2.6258, 2.6498, 2.4111, 2.3749, 2.6725 | 2.5974 |
| 10000 | 0.11.1 | 2.859, 2.6418, 2.4638, 2.4732, 2.3516, 2.3623, 2.4925, 2.1347, 2.5253 | 2.4732 |
| 100000 | 0.11.0 | 20.9048, 18.8129, 18.534, 19.5575, 19.7878, 20.5763, 18.4662, 20.3548, 20.608 | 19.7878 |
| 100000 | 0.11.1 | 19.7386, 19.4177, 20.3082, 20.2145, 19.6851, 19.5682, 19.482, 20.5139, 18.6787 | 19.6851 |

Run `python3 tests/map_cycles.py build/arnie`. Seed 111 selects 32 keys per size. Each cycle deletes a present key, repeats the deletion, deletes another absent key, reinserts and replaces. The test checks absence then compares final order, values and lookups on both maps against Python dicts. Counters include initial growth and all reindexing.

| Keys | Growths | Probes | Longest probe |
|---:|---:|---:|---:|
| 1000 | 9 | 377528 | 206 |
| 10000 | 13 | 4081836 | 206 |
| 100000 | 16 | 39051904 | 639 |

Each successful deletion and replacement here rebuilds the table, so many probes belong to reindexing. Clustering of decimal keys can produce long runs even below half load. These counts cover one key distribution and one host.

## 0.12.0 nested records

On Darwin arm64 with Apple Clang 21.0.0, one run of `/usr/bin/time -p make sanitize` took 31.38 seconds. The following `/usr/bin/time -p make verify` took 15.19 seconds including rebuild. Both passed the shell suite and 33 Python tests. The interpolation probe still warns about redefining memcpy.

For the compiler at 42e63c2, `make bench BASELINE=/path/to/0.11.1/arnie` validated the outputs without timing warnings. Both builds used `-O2`. Each row shows nine alternating samples in milliseconds including startup.

| Workload | Version | Samples (ms) | Median (ms) |
|---|---|---|---:|
| check_4000 | 0.11.1 | 3.1961, 3.4891, 3.4744, 3.211, 3.1145, 3.058, 3.1676, 3.2588, 3.091 | 3.1961 |
| check_4000 | 0.12.0 | 3.4993, 3.4554, 3.2173, 3.4577, 3.3745, 3.2262, 3.1945, 3.2972, 3.1735 | 3.2972 |
| format_4000 | 0.11.1 | 8.8204, 8.7918, 8.6653, 8.948, 8.4743, 8.385, 8.4522, 8.8877, 8.5179 | 8.6653 |
| format_4000 | 0.12.0 | 8.0131, 8.705, 8.0178, 8.7027, 8.5552, 8.8419, 9.1587, 8.6261, 8.8391 | 8.7027 |
| native_build | 0.11.1 | 35.1723, 37.0012, 34.8062, 34.6659, 34.9094, 35.66, 35.788, 35.5154, 38.9693 | 35.5154 |
| native_build | 0.12.0 | 34.2382, 35.2021, 35.5455, 35.2167, 34.9109, 37.9949, 35.0881, 36.0141, 38.2491 | 35.2167 |
| runtime | 0.11.1 | 11.305, 9.9531, 10.3804, 9.7221, 9.7498, 9.6327, 9.7232, 9.3668, 9.6484 | 9.7232 |
| runtime | 0.12.0 | 10.7897, 10.0375, 10.1361, 9.627, 9.5229, 9.7728, 9.5342, 9.3409, 9.5631 | 9.627 |

Both compilers emitted 8,204 bytes of C for the recurrence and reached 2,326,528 peak resident bytes checking 4,000 bindings. These shared fixtures do not measure tree traversal. Run `sh tests/records.sh` for a 4,096-node return, copy and replacement under ASan and UBSan. String accounting reached zero live bytes and excludes the collection buffers.

## 0.12.1 · Explicit interface dispatch

On Darwin arm64 with Apple Clang 21.0.0 at 9451689, one run of `/usr/bin/time -p make sanitize` took 23.35 seconds. The subsequent `/usr/bin/time -p make verify` took 29.52 seconds including rebuild. Both passed the shell suite and 33 Python tests. The existing interpolation probe warned about redefining memcpy.

Run `sh tests/interfaces.sh` to check two receiver types through one parameter, interface copies, effect checking and qualification. Generated C under ASan and UBSan reported four string allocations for dispatch and one for reassignment. Both probes ended with zero live bytes. The milestone script checks that two concrete calls use the same native function directly.

At 179a9af, `make bench BASELINE=/path/to/0.12.0/arnie` validated outputs with no timing warnings. Both compilers used `-O2`. The compiler grew from 138,808 to 155,688 bytes. Peak RSS checking 4,000 bindings rose from 2,326,528 to 2,342,912 bytes. Both emitted 8,204 C bytes and a 33,432-byte executable for the recurrence. These alternating samples include startup on one host. The shared workloads contain no interfaces and cannot estimate dispatch overhead.

| Workload | Version | Samples (ms) | Median (ms) |
|---|---|---|---:|
| check_4000 | 0.12.0 | 3.1866, 3.4065, 3.3747, 3.3435, 3.2635, 3.5801, 3.267, 3.432, 3.249 | 3.3435 |
| check_4000 | 0.12.1 | 3.1204, 3.1924, 3.2238, 3.3735, 3.2899, 3.2907, 3.147, 3.3572, 3.3584 | 3.2899 |
| format_4000 | 0.12.0 | 8.8305, 8.2912, 8.6159, 8.4772, 8.3985, 8.6648, 8.1978, 8.8343, 8.815 | 8.6159 |
| format_4000 | 0.12.1 | 8.2562, 8.9565, 8.6618, 8.6628, 7.9731, 8.2596, 8.6721, 8.4293, 8.7165 | 8.6618 |
| native_build | 0.12.0 | 35.0445, 35.767, 36.9677, 38.2402, 38.5379, 37.0384, 37.0088, 36.9576, 36.8413 | 36.9677 |
| native_build | 0.12.1 | 34.5186, 37.437, 37.4267, 37.1845, 36.676, 36.4094, 37.4696, 39.0745, 36.6728 | 37.1845 |
| runtime | 0.12.0 | 11.6962, 10.3516, 9.7278, 10.1876, 9.9931, 10.1235, 10.1435, 10.108, 9.944 | 10.1235 |
| runtime | 0.12.1 | 10.9845, 10.5078, 10.5245, 9.9636, 9.8127, 10.1808, 10.0878, 10.0845, 10.0945 | 10.0945 |

## 0.13.0 · File and command-line I/O

On Darwin arm64 with Apple Clang 21.0.0 at 9a26970, one run of `/usr/bin/time -p make sanitize` took 39.08 s. The subsequent `/usr/bin/time -p make verify` took 19.39 s including rebuild. The suite checks a closed pipe, exact-block reads, binary and empty files, missing input, bad paths, write failure, ARC and diagnostics.

`make bench BASELINE=/absolute/path/to/0.12.1/arnie` validated outputs without timing warnings. At -O2 the compiler grew from 155,688 to 155,944 bytes. Peak RSS checking 4,000 bindings remained 2,342,912 bytes. Both emitted 8,204 C bytes and 33,432 executable bytes for the integer workload. That workload performs no file transfers. The paired samples include startup.

| Workload | Version | Samples (ms) | Median (ms) |
|---|---|---|---:|
| check_4000 | 0.12.1 | 3.3728, 3.3423, 3.2942, 3.298, 3.3163, 3.226, 3.2095, 3.414, 3.2368 | 3.298 |
| check_4000 | 0.13.0 | 3.3702, 3.4195, 3.2468, 3.2022, 3.5219, 3.5027, 3.116, 3.3565, 3.3841 | 3.3702 |
| format_4000 | 0.12.1 | 8.2111, 8.8762, 8.8048, 8.8897, 8.8557, 8.2919, 8.9015, 8.6535, 8.5682 | 8.8048 |
| format_4000 | 0.13.0 | 8.6054, 8.3813, 8.6973, 8.4328, 8.8523, 8.4072, 8.8538, 8.5976, 8.7781 | 8.6054 |
| native_build | 0.12.1 | 37.449, 37.3543, 37.626, 38.6473, 38.1634, 37.3058, 37.6671, 36.8548, 37.1458 | 37.449 |
| native_build | 0.13.0 | 36.769, 36.4864, 37.4174, 38.1671, 37.9927, 36.4324, 37.2037, 37.8436, 37.2004 | 37.2037 |
| runtime | 0.12.1 | 12.182, 10.2513, 10.072, 10.0535, 10.2143, 10.2068, 10.0895, 10.1699, 10.156 | 10.1699 |
| runtime | 0.13.0 | 11.0879, 10.9503, 10.031, 9.9606, 10.0843, 10.1801, 10.1071, 10.2966, 10.1397 | 10.1397 |

The first implementation (85725b9) performed 56,007 full host-name searches on 8,001 lines in `tools.bench.names(4000)`. Run `sh tests/io.sh` for the counter check. The revised pass visits each lowercase o and compares suffixes only after io or Io. This workload now makes zero full searches. Comparing those two revisions directly with the same paired command produced these additional samples without warnings. Inputs with frequent shared prefixes may see less benefit.

| Workload | Revision | Samples (ms) | Median (ms) |
|---|---|---|---:|
| check_4000 | 85725b9 | 3.4853, 3.7675, 3.5898, 3.553, 3.8006, 3.5004, 3.5902, 3.7647, 3.6358 | 3.5902 |
| check_4000 | 9a26970 | 3.5212, 3.3528, 3.231, 3.2385, 3.4278, 3.3431, 3.4955, 3.1409, 3.3557 | 3.3528 |
| format_4000 | 85725b9 | 8.7119, 9.0234, 9.2078, 8.4412, 9.1502, 8.8532, 9.3352, 9.1429, 8.6564 | 9.0234 |
| format_4000 | 9a26970 | 9.0006, 8.8497, 8.2135, 8.5038, 8.4913, 8.6685, 8.6332, 8.533, 8.9201 | 8.6332 |

For a candidate-only measurement at bc7cd96, build the Arnie program in tests/milestones/0.13.0.sh. In a temporary directory write bytes 0 through 255 repeated 4,096 times as a 1 MiB source. Remove the destination before each copy. Time Python subprocess.run with captured output using perf_counter_ns, then require exit zero, exact stdout `ok`, empty stderr and byte equality. After one warmup the nine elapsed times in ms were 2.2254, 2.4094, 2.0174, 1.8520, 1.8827, 1.7272, 1.7659, 1.8162 and 1.7023. Median 1.8520 ms includes process launch and warm filesystem caches. No fsync or cold disk access was measured.

## 0.13.1 · Buffered file streams

On Darwin arm64 with Apple Clang 21.0.0 at 3a44a83, one run of `/usr/bin/time -p make sanitize` took 36.20 s. The subsequent `/usr/bin/time -p make verify` took 20.24 s including rebuild. The existing interpolation test warns about redefining memcpy.

At e68cdd3, `make bench BASELINE=/absolute/path/to/0.13.0/arnie` validated all outputs without timing warnings. At `-O2` the compiler grew from 155,944 to 156,072 bytes. Both compilers reached 2,342,912 peak resident bytes checking 4,000 bindings and emitted 8,204 C bytes for the recurrence. These alternating samples include startup and exercise no streams.

| Workload | Version | Samples (ms) | Median (ms) |
|---|---|---|---:|
| check_4000 | 0.13.0 | 3.1765, 3.1064, 3.0693, 3.2382, 3.1767, 3.3315, 3.3583, 3.2495, 3.2307 | 3.2307 |
| check_4000 | 0.13.1 | 3.2181, 3.2291, 3.4436, 3.1933, 3.1806, 3.2859, 3.1102, 3.2476, 3.0534 | 3.2181 |
| format_4000 | 0.13.0 | 8.0294, 8.2977, 8.2723, 8.5632, 8.2172, 8.2208, 8.7073, 8.0857, 8.4207 | 8.2723 |
| format_4000 | 0.13.1 | 8.3924, 8.0974, 7.9151, 8.5742, 8.7426, 8.728, 8.3745, 8.8981, 8.3774 | 8.3924 |
| native_build | 0.13.0 | 36.1571, 35.523, 35.5368, 34.9256, 35.16, 35.0556, 34.7994, 35.2142, 34.4915 | 35.16 |
| native_build | 0.13.1 | 36.8308, 35.1138, 36.7528, 36.9738, 35.1737, 35.0752, 34.7477, 34.7782, 34.703 | 35.1138 |
| runtime | 0.13.0 | 11.8262, 9.9675, 9.8517, 9.9329, 9.6459, 9.5988, 9.4168, 10.0006, 10.2065 | 9.9329 |
| runtime | 0.13.1 | 10.7997, 10.5851, 9.8933, 9.722, 9.7027, 9.5758, 9.579, 9.7255, 10.0365 | 9.7255 |

Run `sh tests/milestones/0.13.1.sh "$PWD/build/arnie"` for SHA-256 verification, simulated short writes and close errors, checks for two closes even on early return and ARC checks. The instrumented 1 and 64 MiB copies each peaked at 1,638,400 resident bytes.

For a separate native comparison, build the program in tests/milestones/0.13.0.sh with 0.13.0 and examples/stream.arn with 0.13.1. Generate each input by repeating octets 0 through 255. Warm both once, then alternate order for nine rounds per size. Remove the destination before each copy. Time Python Popen through os.wait4 with perf_counter_ns. Require exit zero, empty stderr, stdout `ok` for the earlier utility and empty for the streaming utility, and matching SHA-256 digests after timing. Peak RSS is the maximum child ru_maxrss in the timed rounds.

| MiB | Version | Samples (ms) | Median (ms) | Peak RSS (bytes) |
|---:|---|---|---:|---:|
| 1 | 0.13.0 | 7.6429, 3.5234, 3.6227, 2.245, 2.3292, 2.1543, 2.1754, 2.0737, 1.9932 | 2.245 | 3,719,168 |
| 1 | 0.13.1 | 6.8596, 4.9429, 2.7738, 2.5746, 2.4188, 2.2607, 1.8363, 1.9377, 1.8585 | 2.4188 | 1,720,320 |
| 64 | 0.13.0 | 18.6625, 19.2054, 16.8596, 16.6672, 22.1593, 18.8336, 17.7753, 19.0849, 18.691 | 18.691 | 137,953,280 |
| 64 | 0.13.1 | 13.2784, 15.7483, 13.4863, 20.4895, 29.6393, 17.7354, 24.0981, 19.5464, 14.4587 | 17.7354 | 1,622,016 |

The 64 MiB whole-file copy peaked above 131 MiB. Streaming stayed below 2 MiB at both sizes with one input and one output open. Timings include launch and warm filesystem caches without fsync. The spread and changing startup costs preclude a speedup claim. Retaining chunks or opening more streams increases memory use.

## What is still missing

These microbenchmarks do not predict application throughput. Add a fixture to each new subsystem before optimising it. Measure ownership and allocation traffic, cold and warm module builds, I/O, parallel scaling and whole-compiler rebuilds as those features ship. The [milestone queue](https://github.com/kludw/arnie/tree/main/milestones) lists the checks and their prerequisites. Compiler correctness, source locations, evaluation order, overflow traps and explicit errors remain mandatory under optimisation.

## 0.14.0 · Module builds

On Darwin arm64 with Apple Clang 21.0.0 at dd5800b, one run of `/usr/bin/time -p make sanitize` took 27.19 s and the following `/usr/bin/time -p make verify` including rebuild took 20.31 s. Both passed 42 Python tests plus the shell suite.

Pair against 0.13.1 with `make bench BASELINE=/absolute/path/to/0.13.1/arnie`. Nine alternating rounds at `-O2` validated outputs with no warnings. Medians include startup.

| Single-file task (ms) | 0.13.1 | 0.14.0 |
|---|---:|---:|
| Check 4,000 bindings | 3.2302 | 3.3670 |
| Format check 4,000 bindings | 8.5738 | 8.5349 |
| Native build | 36.2433 | 36.8099 |
| Integer recurrence | 10.3143 | 10.2693 |

Check samples in milliseconds, baseline first.

- 0.13.1 — 3.4140, 3.2346, 3.2302, 3.1981, 3.2048, 3.3036, 3.1363, 3.3053, 3.0513
- 0.14.0 — 3.3705, 3.2323, 3.3942, 3.3492, 3.3670, 3.4395, 3.4156, 3.2791, 3.2530

Compiler bytes rose from 156,072 to 173,448. Peak RSS in bytes rose from 2,342,912 to 2,375,680 for checking and from 1,458,176 to 1,474,560 for native execution. Generated C stayed at 8,204 bytes and the native executable at 33,432 bytes.

Time ten separate Python subprocess calls per command with perf_counter_ns and captured streams. Require exit zero and empty output. After each build, separately run build/modules and require 42 with a newline and empty stderr. The first invocation and subsequent nine samples in milliseconds were as follows.

- `build/arnie check examples/modules.arn` first 2.6200, then 2.1053, 1.8157, 1.7932, 1.8372, 1.7354, 1.8621, 1.8195, 1.8255, 1.8242. Median after warmup 1.8242.
- `build/arnie build examples/modules.arn -o build/modules` first 38.2873, then 50.3580, 39.2313, 37.6929, 37.5117, 39.0104, 39.4600, 39.6349, 38.1842, 37.5243. Median after warmup 39.0104.

Every invocation reads all three files. The OS cache was uncontrolled. This small example cannot predict large graph costs. Version 0.13.1 rejects the import so there is no paired module timing.

## 0.14.1 · Incremental module builds

On Darwin 27.3.0 arm64 with Apple Clang 21.0.0, one timed run of `make sanitize` took 28.89 s and the following `make verify` including rebuild took 23.27 s. Both passed the shell suite and 42 Python tests. The existing interpolation probe warned about redefining memcpy.

At 059392a, `make bench BASELINE=/absolute/path/to/0.14.0/arnie` validated outputs without timing warnings. At -O2 both emitted 8,204 C bytes for the recurrence. Nine-round single-file medians in milliseconds moved from 3.3377 to 3.3112 for checking 4,000 bindings, 8.5004 to 8.6972 for formatting, 35.9624 to 35.9373 for a native build and 9.6333 to 9.6574 for execution.

Run `python3 tests/cache_pair.py /absolute/path/to/0.14.0/arnie build/arnie`. Each round begins in fresh directories. Alternate compiler order after one warmup. Time the build subprocess and check the executable separately. The unchanged runs print 12, the private multiplication edit prints 36 and the exported bool result prints AFFIRMATIVE. The baseline always builds clean. The candidate uses --cache.

| Stage | Compiler | Samples (ms) | Median (ms) |
|---|---|---|---:|
| cold | 0.14.1 | 38.0832, 38.3103, 38.0121, 38.5237, 37.9376, 38.98, 37.127, 39.1233, 38.1947 | 38.1947 |
| warm | 0.14.1 | 36.2837, 37.3391, 36.685, 37.2852, 36.5272, 37.0814, 36.4205, 37.0424, 37.044 | 37.0424 |
| private | 0.14.1 | 37.3178, 37.1695, 37.2244, 37.0832, 37.2866, 37.425, 37.5726, 37.1135, 37.1735 | 37.2244 |
| signature | 0.14.1 | 38.1903, 37.8161, 37.1857, 37.5985, 37.539, 37.0506, 37.9348, 37.7174, 37.212 | 37.5985 |
| cold | 0.14.0 | 36.1529, 37.7702, 37.3038, 37.4636, 37.0502, 38.0897, 36.7019, 38.3286, 37.6943 | 37.4636 |
| warm | 0.14.0 | 37.764, 37.199, 36.9115, 37.2491, 37.3818, 36.859, 37.207, 37.4612, 37.3472 | 37.2491 |
| private | 0.14.0 | 37.752, 37.6931, 37.4649, 37.1813, 38.0476, 37.1021, 37.3558, 37.0, 38.2331 | 37.4649 |
| signature | 0.14.0 | 37.0034, 37.7943, 36.9547, 37.4126, 37.008, 37.6288, 37.5883, 37.3628, 37.1095 | 37.3628 |

The milestone script checks that the warm build has zero body misses, the private edit has one and the signature edit has two. It also compares against clean builds and truncates entries to check recovery. The warm median fell by 0.2067 ms and the cold median rose by 0.7311 ms. The small differences overlap run-to-run variation. These three-file builds include process startup and a full native compile, with uncontrolled OS caching. They do not establish a speedup.

## 0.14.2 · Bounded parallel builds

On Darwin 27.3.0 arm64 with Apple Clang 21.0.0 at -O2, `make bench BASELINE=/absolute/path/to/0.14.1/arnie` validated output with no timing warnings. Both compilers emitted 8,204 bytes of C. Nine-round medians in milliseconds moved from 3.2140 to 3.3154 for checking 4,000 bindings, 8.6760 to 8.7031 for formatting, 35.5574 to 35.3538 for a native build and 9.8152 to 9.7773 for execution.

Run `python3 tests/jobs_pair.py /absolute/path/to/0.14.1/arnie build/arnie`. The entry imports a chain of 16 libraries or all 16 directly. Each library contains 500 discarded additions. Each build starts without a binary or module cache. Require empty build streams and run each executable separately to check for 16 and empty stderr. Reverse order each round after one warmup. Throughput is the reciprocal of median elapsed time. RSS is the largest wait4 ru_maxrss in each series, including native compiler accounting on this host. It cannot show simultaneous aggregate worker memory.

| Graph | Compiler / jobs | Samples (ms) | Median (ms) | Builds/s | Peak RSS (bytes) |
|---|---|---|---:|---:|---:|
| chain | 0.14.1 | 69.497, 71.1445, 69.5439, 70.5715, 69.6393, 70.0308, 71.3637, 68.5349, 70.3058 | 70.0308 | 14.28 | 67616768 |
| chain | 0.14.2 / 1 | 69.4038, 69.1891, 69.7865, 69.4524, 69.3041, 69.4612, 68.6114, 68.8735, 68.8762 | 69.3041 | 14.43 | 65617920 |
| chain | 0.14.2 / 2 | 77.9709, 78.0615, 78.0995, 78.162, 78.6, 78.3148, 78.3811, 78.6137, 78.0105 | 78.162 | 12.79 | 65650688 |
| chain | 0.14.2 / 4 | 75.8183, 76.1582, 77.1125, 77.3402, 76.4996, 76.395, 76.3833, 76.279, 76.89 | 76.395 | 13.09 | 65634304 |
| wide | 0.14.1 | 69.8143, 72.404, 68.9414, 68.6509, 69.4069, 69.8063, 70.0711, 68.9864, 68.9985 | 69.4069 | 14.41 | 67534848 |
| wide | 0.14.2 / 1 | 69.1211, 68.4646, 68.5997, 71.0697, 69.7322, 68.461, 69.183, 68.8039, 67.999 | 68.8039 | 14.53 | 65683456 |
| wide | 0.14.2 / 2 | 78.2435, 77.3319, 77.4944, 77.736, 79.0747, 78.0201, 77.7054, 79.4865, 78.1968 | 78.0201 | 12.82 | 65634304 |
| wide | 0.14.2 / 4 | 75.3756, 75.5949, 76.0511, 74.903, 76.0796, 75.5104, 75.9038, 76.7555, 76.0823 | 75.9038 | 13.17 | 65683456 |

Four jobs took 7.09 ms longer on the chain and 7.10 ms longer on the wide graph than one candidate job. These small bodies provide little work to offset process startup and temporary files. Shared discovery and the final C compilation are serial. OS caches were uncontrolled. The results support keeping serial mode as the default.

At d7c51e7, one timed `make sanitize` took 32.69 s. The subsequent `make verify` including rebuild took 23.25 s. Both passed the shell suite and 43 Python tests. The existing interpolation probe warned about redefining memcpy.

## 0.14.3 · API and project context

On Darwin 27.3.0 arm64 with Apple Clang 21.0.0 at -O2, `make bench BASELINE=/absolute/path/to/0.14.2/arnie` at bb6666c validated outputs with no timing warnings. Compiler size grew from 174,392 to 191,128 bytes. Both emitted 8,204 bytes of C and reached 2,375,680 bytes peak RSS checking 4,000 bindings. Nine-round medians in milliseconds went from 3.9301 to 3.6635 for that check, 9.1985 to 8.8841 for formatting, 38.3215 to 38.5172 for native build and 10.4644 to 10.3354 for execution.

Check samples in milliseconds, including startup.

- 0.14.2 — 4.1690, 3.8334, 4.4554, 3.9301, 4.0392, 3.7304, 4.0644, 3.4889, 3.3985
- 0.14.3 — 4.0222, 3.9383, 3.7044, 3.5805, 3.6635, 3.3688, 3.7647, 3.4915, 3.4177

Time Python subprocess.run with perf_counter_ns and captured streams on examples/modules.arn. After one warmup reverse command order each round. Require exit zero, empty stderr, silent checks and untruncated JSON listing plus and twice for context, only twice for describe.

| Version and command | Samples (ms) | Median (ms) |
|---|---|---:|
| 0.14.2 check | 1.7700, 1.7662, 1.6821, 1.5682, 1.4434, 1.5294, 1.3506, 1.3954, 1.3502 | 1.5294 |
| 0.14.3 check | 1.8331, 1.7671, 1.6514, 1.5196, 1.5357, 1.4989, 1.5404, 1.5304, 1.5397 | 1.5397 |
| 0.14.3 context | 1.7080, 1.7617, 1.6047, 1.5160, 1.4451, 1.5496, 1.5371, 1.5781, 1.5406 | 1.5496 |
| 0.14.3 describe | 1.6698, 1.7053, 1.5125, 1.5214, 1.5641, 1.3612, 1.4860, 1.4924, 1.3708 | 1.5125 |

The previous compiler lacks both query commands. These samples on a small project include startup and uncontrolled OS caching. Differences overlap the observed variation and cannot establish a speedup.

At 8f8cf72, one timed `make sanitize` took 35.18 s and the following `make verify` including rebuild took 24.71 s. Both passed the shell suite and 43 Python tests. The existing interpolation probe warned about redefining memcpy.

## 0.15.0 · Lexer in Arnie

On Darwin arm64 with Apple Clang 21.0.0, `make bench BASELINE=/absolute/path/to/0.14.3/arnie` validated output without timing warnings. At -O2 the compiler grew from 191,128 to 211,848 bytes. Both generated 8,204 bytes of C for the recurrence. The nine-round medians in milliseconds moved from 3.3463 to 3.2308 for checking 4,000 bindings, 8.7494 to 8.6272 for formatting, 34.9937 to 35.0806 for a native build and 9.8862 to 10.0300 for execution. These workloads exercise the unchanged bootstrap paths.

Check samples in milliseconds, including startup.

- 0.14.3 — 3.2957, 3.2461, 3.4195, 3.3463, 3.4063, 3.1599, 3.3582, 3.2172, 3.356
- 0.15.0 — 3.4101, 3.2243, 3.1361, 3.1653, 3.2791, 3.2223, 3.3877, 3.3508, 3.2308

Run `make build/scanner`. Time Python subprocess.run with perf_counter_ns and captured output on `build/scanner src/scanner.arn`. Require success, empty stderr and identical bytes to `build/arnie tokens src/scanner.arn`. The same scanner built by 0.14.3 also produced identical output. After one warmup the nine standalone samples in milliseconds were 2.6243, 2.7328, 2.6835, 2.5313, 3.0331, 2.8977, 2.8331, 2.5797 and 2.6910. For 10,451 source bytes and 3,368 rows the median was 2.691 ms or 3.70 MiB/s. Separately, `/usr/bin/time -l build/scanner src/scanner.arn >/dev/null` reported peak RSS of 1,671,168 bytes. Process launch and token formatting contribute to these measurements. One small file cannot predict large-input throughput.

One timed `make sanitize` took 39.16 s and the following `make verify` including rebuild took 25.99 s. Both passed the shell suite, scanner fixtures and 43 Python unit tests. The existing interpolation probe warned about redefining memcpy.

## 0.16.0 · Parser in Arnie

On Darwin arm64 with Apple Clang 21.0.0 at -O2, `make bench BASELINE=/absolute/path/to/0.15.0/arnie` validated outputs without warnings. The compiler grew from 211,848 to 267,272 bytes. Both emitted 8,204 bytes of C and a 33,432-byte native executable. Peak RSS for checking 4,000 bindings rose from 2,392,064 to 2,408,448 bytes. The nine alternating rounds measured the existing bootstrap paths.

| Workload | 0.15.0 median (ms) | 0.16.0 median (ms) |
|---|---:|---:|
| Check 4,000 bindings | 3.3575 | 3.3590 |
| Format check 4,000 bindings | 8.8013 | 8.9431 |
| Native build | 34.9658 | 35.2038 |
| Integer recurrence | 9.7532 | 9.7115 |

Check samples in milliseconds, in collection order.

- 0.15.0 — 3.2567, 3.3906, 3.2298, 3.2668, 3.4294, 3.3665, 3.0251, 3.4669, 3.3575
- 0.16.0 — 3.3812, 3.1491, 3.457, 3.118, 3.2869, 3.4695, 3.3445, 3.4649, 3.359

Time Python subprocess.run with perf_counter_ns and captured streams on `build/arnie parse src/scanner.arn`. Require success, empty stderr and identical output to the warmup. For 13,333 input bytes and 1,922 rows the nine samples in milliseconds were 2.678, 2.4962, 2.4646, 2.41, 2.4859, 2.2535, 2.3337, 2.3503 and 2.2158. Median 2.41 ms. A separate `/usr/bin/time -l build/arnie parse src/scanner.arn >/dev/null` reported 1,998,848 peak resident bytes. These measurements include startup, scanning and formatting the tree on one file. Version 0.15.0 lacks the parse command.

One timed run of `/usr/bin/time -p make sanitize` took 41.33 seconds. The following `/usr/bin/time -p make verify` including rebuild took 27.21 seconds. Both passed the shell suite, scanner and parser fixtures and 43 Python unit tests. The existing interpolation probe warned about redefining memcpy.

## 0.16.1 · Parser recovery at scale

On Darwin 27.3.0 arm64 with Apple Clang 21.0.0, one timed run of `/usr/bin/time -p make sanitize` took 35.47 s. The following `/usr/bin/time -p make verify` took 24.31 s including rebuild. Both passed the shell suite, scanner and parser fixtures and 43 unit tests. The existing interpolation probe warned about redefining memcpy.

At -O2, `make bench BASELINE=/absolute/path/to/0.16.0/arnie` validated outputs without timing warnings. Nine-round medians in milliseconds moved from 3.4480 to 3.3990 for checking 4,000 bindings, 8.8426 to 9.0420 for formatting, 37.0620 to 37.4148 for native build and 10.2452 to 10.2700 for execution. Both emitted 8,204 C bytes and reached 2,408,448 bytes peak RSS for the large check. Compiler size rose from 267,272 to 267,368 bytes.

For parse measurements use the CRLF fixture from tests/parser.py with 1,000 and 10,000 malformed functions and its 128-suite legal loop fixture. Time Python subprocess.run with perf_counter_ns and captured output on `arnie parse FILE`. Warm each compiler once, then alternate order for nine rounds. Require stable streams, exit 1 and the same first diagnostic at byte 24 on malformed input. Check all 16 candidate offsets and require identical successful dumps on the legal input. Measure peak RSS separately with `/usr/bin/time -l`.

| Input | Version | Diagnostics | Samples (ms) | Median (ms) | Peak RSS (bytes) |
|---|---|---:|---|---:|---:|
| 1000 | 0.16.0 | 5003 | 6.5157, 6.3567, 6.5689, 7.0522, 7.4116, 6.7118, 7.2368, 7.1167, 6.7633 | 6.7633 | 2686976 |
| 1000 | 0.16.1 | 16 | 2.4251, 2.4565, 2.6065, 3.6613, 2.5902, 2.4215, 2.5388, 2.2817, 2.505 | 2.505 | 2654208 |
| 10000 | 0.16.0 | 50003 | 52.949, 54.575, 53.4449, 50.7878, 50.3883, 55.6691, 54.7814, 50.883, 57.0599 | 53.4449 | 11911168 |
| 10000 | 0.16.1 | 16 | 9.5889, 9.2123, 8.8993, 8.8823, 9.6965, 9.8664, 9.1475, 8.9831, 10.3521 | 9.2123 | 11845632 |
| 128 suites | 0.16.0 | 0 | 2.0293, 2.1472, 2.0073, 1.9705, 2.0565, 1.8614, 1.8814, 1.7319, 1.8976 | 1.9705 | 2162688 |
| 128 suites | 0.16.1 | 0 | 1.7755, 1.8679, 1.837, 1.7756, 1.8587, 1.9522, 1.7581, 1.6471, 1.9377 | 1.837 | 2179072 |

Stopping after 16 errors avoids most parsing and diagnostic output on these malformed files. The scanner still stores every significant token, so peak memory grows with input size. Timings include startup, pipe traffic and concurrent verification on one host. They cannot establish a general speedup on valid files.

## 0.17.0 name resolution

On Darwin arm64 with Apple Clang 21.0.0, one run of `/usr/bin/time -p make sanitize` took 51.80 s. The following `/usr/bin/time -p make verify` including rebuild took 29.19 s. The compiler sources at 68ad662 were built with VERSION set to 0.17.0. The optimized rebuild matched the measured compiler SHA-256.

`make bench BASELINE=/path/to/0.16.1/arnie` validated outputs and reported no timing warnings. The compiler grew from 267,368 to 352,968 bytes. Both emitted 8,204 bytes of C and a 33,432-byte executable. Checking 4,000 bindings used 2,408,448 and 2,392,064 peak resident bytes respectively. These nine-round medians in milliseconds include startup.

| Workload | 0.16.1 | 0.17.0 |
|---|---:|---:|
| Check 4,000 | 3.3693 | 3.4245 |
| Format check 4,000 | 8.8803 | 8.8723 |
| Native build | 37.2275 | 37.3447 |
| Integer recurrence | 10.1670 | 10.1721 |

The paired workloads exercise the bootstrap. To measure the new pass separately, time `build/arnie resolve FILE` using Python subprocess.run with capture_output and perf_counter_ns. Warm up once and require exit zero, identical stdout and empty stderr across nine further runs per input. The medians were 1.8325 ms for examples/resolution.arn (17 rows), 1.7670 ms for examples/modules.arn (16 rows) and 4.7420 ms for src/scanner.arn including syntax dependencies (2,227 rows). The last nine timings were 4.7243, 4.9097, 4.6982, 4.6103, 4.7551, 4.6717, 4.7420, 5.2167 and 5.0648 ms. These samples include concurrent verification on one host. The previous release has no resolve command.

## 0.18.0 · Type and effect comparison

On Darwin arm64 at 3a190ea, one timed run of `/usr/bin/time -p make sanitize` took 48.21 s. The following `make verify` took 25.46 s including rebuild. Both ran the shell suite and 43 unit tests. The existing interpolation probe warned about redefining memcpy. Separately `/usr/bin/time -p python3 tests/checker.py build/arnie` took 0.16 s for 39 pairs of compiler processes. Nine accepted inputs and 30 primary error codes and spans agreed.

Time Python subprocess.run with captured streams using perf_counter_ns on `build/arnie check examples/returns.arn` and `build/arnie typecheck examples/returns.arn`. Warm both once and alternate order over nine rounds. Require successful exits with both streams empty. Samples in milliseconds include startup and concurrent verification.

- check, median 1.7364 — 1.9125, 1.7805, 1.6919, 1.744, 1.5907, 1.739, 1.4792, 1.7364, 1.6449
- typecheck, median 1.7707 — 1.7892, 1.8335, 1.7707, 1.5263, 1.6112, 1.8135, 1.7151, 1.5737, 1.8731

The two commands have different coverage. These overlapping timings on one small program do not establish a speedup. The previous version lacks typecheck.

At 3dc2fd3 with Apple Clang 21.0.0 and -O2, `make bench BASELINE=/absolute/path/to/0.17.0/arnie` validated all outputs with no timing warnings. Compiler size rose from 352,968 to 409,496 bytes. Both versions emitted 8,204 C bytes, produced a 33,432-byte executable and used 2,392,064 peak resident bytes for the large check. The first runtime samples were high on both versions (21.859 and 14.4118 ms). These nine-round medians include startup and measure bootstrap paths.

| Workload in ms | 0.17.0 | 0.18.0 |
|---|---:|---:|
| Check 4,000 bindings | 3.4315 | 3.3326 |
| Format check 4,000 bindings | 9.0498 | 9.0420 |
| Native build | 36.4638 | 36.7273 |
| Integer recurrence | 10.3100 | 10.2530 |

## 0.18.1 · Differential conformance

On Darwin 27.3.0 arm64 with Apple Clang 21.0.0 at -O2, `make bench BASELINE=/absolute/path/to/0.18.0/arnie` at da606fb validated all outputs without timing warnings. Compiler size grew from 409,496 to 409,592 bytes. Both produced 8,204 C bytes and a 33,432-byte executable. Peak RSS for the large check was 2,392,064 bytes for each.

| Workload | 0.18.0 median (ms) | 0.18.1 median (ms) |
|---|---:|---:|
| Check 4,000 | 3.8030 | 3.4710 |
| Format check 4,000 | 9.8384 | 9.9940 |
| Native build | 38.7797 | 38.6298 |
| Integer recurrence | 10.4196 | 10.3711 |

Large check samples in milliseconds after warmup, alternating compiler order.

- 0.18.0 — 3.8030, 3.4979, 4.0666, 4.0540, 4.3432, 3.8150, 3.5997, 3.6694, 3.8000
- 0.18.1 — 3.2794, 3.5364, 3.3797, 3.9499, 3.4450, 3.8668, 3.6651, 3.3374, 3.4710

One run of `/usr/bin/time -p build/arnie conformance` took 0.94 s. All eleven cases agreed, including five rejections and a runtime overflow. The focused `python3 tests/conformance.py build/arnie` took 3.45 s including repeated divergence reports and setup failures. The previous release lacks this command. The paired workloads exercise the existing bootstrap paths. Samples include startup and concurrent work on one machine and do not establish a speedup.

One timed `make sanitize` took 47.44 s and the following `make verify` took 33.63 s including rebuild. Both passed the shell suite and 43 unit tests. The existing interpolation probe warned about redefining memcpy. The rebuilt compiler matched the benchmark SHA-256.

## 0.19.0 · Typed IR and ownership

On Darwin arm64 with Apple Clang 21.0.0 at -O2, `make bench BASELINE=/absolute/path/to/0.18.1/arnie` validated outputs without timing warnings. Compiler sources at 557922f with VERSION set to 0.19.0 grew the binary from 409,592 to 500,856 bytes. Both compilers emitted 8,204 C bytes and produced a 33,432-byte executable. Peak RSS checking 4,000 bindings rose from 2,392,064 to 2,408,448 bytes. Nine alternating rounds measured the existing bootstrap paths.

| Workload | 0.18.1 median (ms) | 0.19.0 median (ms) |
|---|---:|---:|
| Check 4,000 | 3.6093 | 3.5203 |
| Format check 4,000 | 9.0959 | 9.2184 |
| Native build | 37.7145 | 36.8999 |
| Integer recurrence | 10.3827 | 10.4558 |

Time Python subprocess.run with captured streams using perf_counter_ns on `build/arnie ir examples/ownership.arn`. Require success, empty stderr and an identical 849-byte dump each time. After one warmup the samples in milliseconds were 2.1977, 2.0309, 1.9364, 1.8142, 1.7159, 1.7836, 1.8394, 1.6918 and 1.8028. Median 1.8142 ms. The previous release lacks this command. One run of `/usr/bin/time -p python3 tests/ir.py build/arnie` took 0.54 s. Measurements include process startup and concurrent work on one host. This small graph cannot predict large-input cost.

One timed `make sanitize` took 46.53 s. The following `make verify` took 31.30 s including rebuild. Both passed the shell suite and 43 unit tests. The existing interpolation probe warned about redefining memcpy. The rebuilt executable matched the benchmark binary byte for byte.

## 0.19.1 · Verified IR optimisation

On Darwin arm64 with Apple Clang 21.0.0 at -O2, `make bench BASELINE=/absolute/path/to/0.19.0/arnie` at 52ec449 validated output and reported no timing warnings. The compiler grew from 500,856 to 501,272 bytes. Both emitted 8,204 C bytes, produced a 33,432-byte executable and reached 2,408,448 peak resident bytes checking 4,000 names. Nine alternating rounds measured the unchanged bootstrap paths.

| Workload | 0.19.0 median (ms) | 0.19.1 median (ms) |
|---|---:|---:|
| Check 4,000 | 3.7678 | 3.6394 |
| Format check 4,000 | 9.1581 | 9.1914 |
| Native build | 38.1558 | 39.8857 |
| Integer recurrence | 10.4026 | 10.3793 |

Time Python subprocess.run with captured streams and perf_counter_ns on `build/arnie ir examples/optimized.arn` and `build/arnie ir-opt examples/optimized.arn`. Require success, empty stderr and stable output for each command. After one warmup, reverse order each round. The samples in milliseconds include startup and concurrent verification. Their overlap on one small file gives no evidence of a speedup.

- ir, 546 bytes, median 1.6171 — 1.6171, 1.6943, 1.5902, 1.8386, 1.5405, 1.4919, 1.5137, 1.8195, 2.4096
- ir-opt, 364 bytes, median 1.5849 — 1.7195, 1.5599, 1.6911, 1.5849, 1.579, 1.538, 1.5611, 1.5878, 2.1411

One run of `/usr/bin/time -p sh tests/milestones/0.19.1.sh "$PWD/build/arnie"` took 0.11 s. The test executes both dumps with a single-block stack model. The block shrank from 31 to 21 instructions including return. Both printed ab before the discarded addition overflowed, matching native execution. Retains and releases before the trap fell from three each to one each. Substituting a value one below the maximum in both dumps also printed zero and released the final owner. These are model counts for one string allocation. Native execution still uses the bootstrap.

One timed run of `make sanitize` took 47.98 s. The following `make verify` took 33.02 s including rebuild. Both passed the shell suite and 43 unit tests. The existing interpolation probe warned about redefining memcpy.

## 0.20.0 · C emission from typed IR

On Darwin arm64 with Apple Clang 21.0.0, the optimized compiler at c11fe81 took 0.49 s for `/usr/bin/time -p sh tests/milestones/0.20.0.sh "$PWD/build/arnie"` and 4.40 s for `/usr/bin/time -p python3 tests/emitter.py build/arnie /path/to/0.19.1/arnie`. The latter matched 13 native runs including traps and four diagnostic failures. A separate pass across all 14 examples accepted by ir took 5.31 s. For each, compile the previous emit-c output at -O0 and emit-ir at -O2 with -std=c17 -DARNIE_ARC_STATS. Exit status, stdout and stderr including the full ARC report agreed.

For each emission command on examples/emitter.arn, time Python subprocess.run with capture_output and perf_counter_ns. Require success, empty stderr and stable C bytes. After one warmup, reverse order each round. These samples in milliseconds include concurrent verification, startup and pipe traffic. One small file cannot establish a speedup.

- emit-ir, 8,497 bytes, median 1.6092 — 1.5321, 1.6338, 1.6092, 1.5824, 1.6516, 1.7497, 1.45, 1.637, 1.5725
- emit-c, 8,304 bytes, median 1.7748 — 1.8029, 1.8905, 1.7547, 1.7292, 1.7703, 1.9989, 1.7497, 1.7748, 1.9603

`make bench BASELINE=/absolute/path/to/0.19.1/arnie` at c11fe81 validated all outputs with no timing warnings. These nine-round medians measure the existing bootstrap commands at -O2. Compiler size grew from 501,272 to 536,104 bytes. Peak RSS for the large check rose from 2,408,448 to 2,424,832 bytes. Both emitted 8,204 bytes of C and a 33,432-byte executable for the recurrence.

| Workload | 0.19.1 median (ms) | 0.20.0 median (ms) |
|---|---:|---:|
| Check 4,000 | 3.3498 | 3.4761 |
| Format check 4,000 | 9.0391 | 8.9165 |
| Native build | 36.0885 | 36.0471 |
| Integer recurrence | 10.0610 | 10.1686 |

One timed make sanitize took 75.02 s. The subsequent make verify took 41.02 s including rebuild. Both passed the shell suite and 43 Python unit tests. The existing interpolation probe warned about redefining memcpy. The rebuilt compiler matched the measured executable byte for byte.

## 0.20.1 · Generated C quality

On Darwin 27.3.0 arm64 with Apple Clang 21.0.0, run `python3 tests/quality.py /path/to/0.20.0/arnie build/arnie` to reproduce the comparison. One run took 4.39 s. It checks stable emission, compiles standalone C17 and requires exit zero, exact output and empty stderr on every run. Scalar prints 42. The remaining programs run 100,000 iterations. The loop sums indices, the branch changes its increment halfway, the record sums two fields and the ownership loop concatenates and encodes strings. The handwritten controls check integer addition and guard allocation, reference count and size overflow where applicable. Records use the unchanged emit-c path. The other four use emit-ir.

C bytes are handwritten / 0.20.0 / 0.20.1. Operation pairs are before / after. Counts cover static statements in main. Cell copies read a slot into a stack cell. Cell branches test a stack cell before a goto. Neither pattern applies to the record control. ARC calls exclude runtime helper bodies.

| Case | C bytes | Cell copies | Checked calls | Cell branches | ARC calls |
|---|---|---|---|---|---|
| scalar | 302 / 7984 / 1594 | 1 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| loop | 391 / 8302 / 2570 | 5 / 4 | 2 / 2 | 1 / 1 | 0 / 0 |
| branch | 407 / 8518 / 2786 | 6 / 5 | 3 / 3 | 2 / 2 | 0 / 0 |
| record | 453 / 8312 / 8312 | 0 / 0 | 3 / 3 | 0 / 0 | 0 / 0 |
| ownership | 1160 / 8633 / 5177 | 5 / 4 | 2 / 2 | 1 / 1 | 4 / 4 |

After one warmup, execution order rotates over nine rounds. Binary bytes and median milliseconds follow the same three-way order. Ratios divide each generated median by the handwritten median.

| Case | Flags | Binary bytes | Median ms | Before / hand | After / hand |
|---|---|---|---|---|---|
| scalar | -O0 | 33432 / 33432 / 33432 | 1.5096 / 1.5487 / 1.4574 | 1.026 | 0.965 |
| scalar | -O2 | 33432 / 33432 / 33432 | 1.3803 / 1.3918 / 1.3701 | 1.008 | 0.993 |
| loop | -O0 | 33480 / 33608 / 33608 | 2.1275 / 2.1925 / 2.1511 | 1.031 | 1.011 |
| loop | -O2 | 33496 / 33592 / 33592 | 1.467 / 1.5073 / 1.4506 | 1.027 | 0.989 |
| branch | -O0 | 33480 / 33608 / 33608 | 1.8923 / 2.355 / 2.1488 | 1.245 | 1.136 |
| branch | -O2 | 33496 / 33656 / 33656 | 1.6766 / 1.741 / 1.6907 | 1.038 | 1.008 |
| record | -O0 | 33480 / 33608 / 33608 | 1.8655 / 2.5603 / 2.5226 | 1.372 | 1.352 |
| record | -O2 | 33496 / 33592 / 33592 | 1.8073 / 1.8356 / 1.7079 | 1.016 | 0.945 |
| ownership | -O0 | 33800 / 50648 / 50648 | 3.5009 / 4.5256 / 4.5194 | 1.293 | 1.291 |
| ownership | -O2 | 33432 / 33720 / 33720 | 1.3928 / 2.7091 / 2.7271 | 1.945 | 1.958 |

All four IR outputs shrank before host optimization. Executable sizes were unchanged between versions. Startup, concurrent checks and host optimization of constant inputs can dominate these small workloads. In particular, the host can eliminate work in the handwritten ownership loop. No general runtime speedup follows. The JSON includes all samples. Ownership samples at -O2 in milliseconds follow.

- hand — 1.4782, 1.3928, 1.4526, 1.3019, 1.3779, 1.3889, 1.459, 1.4006, 1.387
- before — 3.0192, 2.7091, 2.7253, 2.8496, 2.693, 2.5868, 2.6735, 2.6553, 2.734
- after — 2.7938, 2.7271, 3.025, 2.711, 2.6441, 2.6353, 2.7338, 2.6822, 2.7363

`make bench BASELINE=/absolute/path/to/0.20.0/arnie` with compiler sources at ba92f29 and VERSION set to 0.20.1 validated all outputs with no timing warnings. The nine-round bootstrap medians in milliseconds were 3.2876 / 3.1977 for checking 4,000 names, 8.5836 / 8.5397 for formatting, 35.2739 / 35.2925 for native build and 9.6579 / 9.6687 for execution. Large check peak RSS was 2,424,832 / 2,392,064 bytes. Compiler size rose from 536,104 to 553,240 bytes. Both produced 8,204 C bytes and a 33,432-byte executable for the recurrence.

One timed `make sanitize` took 51.87 s and the subsequent `make verify` including rebuild took 37.60 s. Both passed the shell suite and 43 unit tests. The existing interpolation probe warned about redefining memcpy. The rebuilt binary matched the measured compiler byte for byte. One run of `sh tests/milestones/0.20.1.sh "$PWD/build/arnie"` took 0.30 s.

## 0.21.0 · Native driver in Arnie

On Darwin arm64 with Apple Clang 21.0.0 at -O2, `make bench BASELINE=/absolute/path/to/0.20.1/arnie` validated output and reported no timing warnings. Compiler sources at 454ea42 with VERSION set to 0.21.0 grew the executable from 553,240 to 554,328 bytes. Peak RSS checking 4,000 bindings rose from 2,408,448 to 2,424,832 bytes. Both emitted 8,204 C bytes and a 33,432-byte native executable.

| Workload | 0.20.1 median (ms) | 0.21.0 median (ms) |
|---|---:|---:|
| Check 4,000 bindings | 3.3451 | 3.3591 |
| Format check 4,000 bindings | 8.6169 | 8.6880 |
| Native build | 35.6172 | 35.4283 |
| Integer recurrence | 10.1792 | 9.7673 |

Native build samples in milliseconds after warmup, alternating compiler order.

- 0.20.1 — 35.6172, 35.1378, 35.8253, 35.7834, 36.5522, 35.3415, 35.8371, 35.1043, 35.3420
- 0.21.0 — 36.4919, 35.4283, 35.4254, 35.9487, 35.8398, 34.9873, 35.1830, 35.7970, 35.3818

The native build includes cc and process startup. The recurrence runs the built program directly, so it excludes argument forwarding. The first runtime sample was high for both versions (20.6544 and 14.5325 ms). These measurements on one host do not establish a speedup.

One optimized run of `/usr/bin/time -p sh tests/milestones/0.21.0.sh "$PWD/build/arnie"` took 0.20 s. It compares direct execution with run through the driver in a directory with spaces. The previous release rejects the delimiter.

For each of the 46 examples/*.arn inputs, compare the return code, stdout and stderr of both compilers with Python subprocess.run and capture_output on check and emit-c. All 92 pairs matched. One run of `/usr/bin/time -p python3 tests/driver.py build/arnie` took 0.19 s, including missing cc, compiler failure, signal handling and cleanup.

One timed make sanitize took 68.89 s and the following make verify took 39.24 s including rebuild. Both passed the shell suite and 43 unit tests. The existing interpolation probe warned about redefining memcpy. The rebuilt compiler matched the measured executable byte for byte.

## 0.22.0 · Formatter and diagnostics parity

On Darwin arm64 with Apple Clang 21.0.0 and -O2, run `make bench BASELINE=/absolute/path/to/0.21.0/arnie`. The first port at d0957eb with VERSION 0.22.0 raised a format_4000 warning (8.5219 to 10.3727 ms). Review found that both indentation lists were copied on every code line. Revision 9084a6f reuses them when the current indentation and variant state are unchanged. The generated formatter still crosses the host interface for individual bytes.

All three subsequent paired runs validated outputs. Each median below covers nine alternating samples after warmup. Only the first run triggered a review warning, for format_4000. There is a remaining formatting cost on this workload. Timings include startup on a shared host.

| Format 4,000 | 0.21.0 median ms | 0.22.0 median ms |
|---|---:|---:|
| Run 1 | 8.4522 | 10.1020 |
| Run 2 | 8.5338 | 9.8055 |
| Run 3 | 8.5868 | 9.5587 |

First run formatting samples in milliseconds in collection order.

- 0.21.0 — 8.7990, 8.3659, 8.3377, 8.8429, 8.4250, 8.4522, 8.9118, 8.9403, 8.4015
- 0.22.0 — 10.0838, 10.0790, 10.3079, 10.5287, 10.2677, 9.7168, 10.1020, 9.6847, 10.2620

In run 3, check_4000 medians were 3.3285 and 3.2035 ms, native builds 35.4260 and 35.5625 ms, and recurrence execution 9.6419 and 9.6850 ms. Both emitted 8,204 C bytes and a 33,432-byte executable. Compiler size rose from 554,328 to 558,072 bytes and peak check RSS from 2,424,832 to 2,441,216 bytes.

One optimized run of `/usr/bin/time -p sh tests/milestones/0.22.0.sh "$PWD/build/arnie"` took 0.25 s. The two formatter passes agreed with the C reference. Running `/usr/bin/time -p python3 tests/parity.py` took 1.25 s. All 59 inputs agreed across five paired commands. Separate tests compared private driver formatting, misplaced interpolation terminators and the nesting limit, and detected a deliberately mismatched reference.

For an additional command check, enumerate examples/**/*.arn recursively (49 files including top-level examples). Use Python subprocess.run with capture_output and a 30 s timeout on tokens, parse, typecheck, resolve, ir, ir-opt, emit-ir, context, describe and layout. Comparing 0.21.0 with 9084a6f yielded 490 matching triples of exit code, stdout and stderr. These include shared rejections and do not show that the experimental passes accept the entire corpus.

One timed make sanitize took 87.19 s and the following make verify including rebuild took 61.08 s. Both passed the shell suite and 43 unit tests. The existing interpolation probe warned about redefining memcpy. The rebuilt executable matched the measured compiler byte for byte.

## 0.22.1 · Reproducible build manifests

On Darwin arm64 with Apple Clang 21.0.0 and -O2, `make bench BASELINE=/absolute/path/to/0.22.0/arnie` at d81f38d validated outputs without timing warnings. Over nine alternating samples the median times in milliseconds for 0.22.0 and 0.22.1 were 3.6526 and 3.5240 for checking 4,000 bindings, 10.5602 and 10.2808 for formatting, 36.8216 and 37.7596 for native builds and 10.2721 and 10.1618 for execution. Compiler bytes rose from 558,072 to 558,168. Both emitted 8,204 C bytes and 33,432 executable bytes, with peak large-check RSS of 2,441,216 bytes.

For the optional cost, time `build/arnie build examples/manifest.arn -o build/demo` with Python subprocess.run and captured streams. Rotate the three commands below each round after one warmup. Require empty stderr, successful exits and exactly 24 followed by LF from each executable. Check each reported executable SHA-256 against the file. All ten reports were byte-identical. Samples include startup, Python and both cc queries when enabled, with concurrent tests on one host.

| Invocation | Samples (ms) | Median (ms) |
|---|---|---:|
| 0.22.0 | 37.2335, 38.1941, 37.6805, 36.5075, 37.2151, 37.2376, 37.1597, 37.2894, 36.5712 | 37.2335 |
| 0.22.1 | 37.0635, 37.714, 37.893, 37.7767, 37.3243, 37.3267, 36.6564, 36.4631, 36.751 | 37.3243 |
| 0.22.1 with --manifest | 106.3381, 105.24, 104.1068, 103.2401, 103.8966, 104.5793, 103.5901, 103.6984, 103.2366 | 103.8966 |

One optimized run of `/usr/bin/time -p sh tests/milestones/0.22.1.sh "$PWD/build/arnie"` took 0.54 s. It compared generated C, program output, source diagnostics and manifest data in two directories. Each executable digest was checked independently. A deliberately stale imported input hash failed verification.

One timed make sanitize took 66.27 s and the subsequent make verify including rebuild took 45.33 s. Both passed the shell suite and 43 Python tests. The existing interpolation probe warned about redefining memcpy. The rebuilt compiler matched the measured executable byte for byte.

## 0.23.0 · Mixed compiler fixed point

On Darwin arm64 with Apple Clang 21.0.0 and -O2, `make bench BASELINE=/absolute/path/to/0.22.1/arnie` with compiler sources at 55ec09c validated all outputs with no warnings. Compiler size grew from 558,168 to 558,200 bytes. Both emitted 8,204 bytes of C for the recurrence and produced 33,432-byte executables. Large check peak RSS was 2,441,216 bytes for both compilers.

| Workload | 0.22.1 median ms | 0.23.0 median ms |
|---|---:|---:|
| Check 4,000 | 3.3074 | 3.2349 |
| Format check 4,000 | 9.8729 | 9.9036 |
| Native build | 34.9732 | 35.6848 |
| Integer recurrence | 9.8337 | 9.7348 |

The nine alternating samples include process startup and measure the default build. These small differences on one machine do not establish a speedup. The 4,000-binding check samples in milliseconds were as follows.

- 0.22.1 — 3.1983, 3.039, 3.1815, 3.3366, 3.3444, 3.2272, 3.3311, 3.3074, 3.327
- 0.23.0 — 3.4745, 3.394, 3.0807, 3.2349, 3.3708, 3.2318, 3.4753, 3.1248, 3.09

One optimized run of `/usr/bin/time -p sh tests/milestones/0.23.0.sh "$PWD/build/arnie"` took 0.24 s. It checked both translations against the local bootstrap and rejected the driver under ordinary emission. The previous release cannot translate its own driver with driver-c.

At 4c5abbd, `/usr/bin/time -p make self-check` took 93.79 s including the full shell suite and 44 Python tests on each of stages 2 and 3. All 53 artifacts agreed, comprising 49 examples, two normalised diagnostics and both compiler units. The scanner translation was 455,592 bytes (SHA-256 b602008e0120004caa11ff2e0e40133b770fa57957ed87c6ff77724ab841bb98) and the driver was 48,129 bytes (96932a2d4aa9643423d4b1ee53514ab56ca0e2fde4fc786212574d214b60e64f). The comparator test rejected changed and missing artifacts. The shared C checker and emitter limit what these results establish.

One timed make sanitize took 68.17 s. The subsequent make verify took 43.67 s including rebuild. Both passed the shell suite and 44 Python tests. These timings include concurrent work. The interpolation probe retained its existing memcpy macro warning. The rebuilt executable matched the benchmark SHA-256.

## 0.23.1 · Self-build profiles

Run `make self-profile` in a full checkout. The [raw measurements](./self-profile.json) include compiler hashes, individual samples, phase counters and output digests. On Darwin 27.3.0 arm64 with Apple Clang 21.0.0 at -O2, the command took 1.44 s including building the frozen 0.22.1 C bootstrap. After a warmup, nine alternating rounds compared that executable with the mixed 0.23.1 compiler on identical inputs. Exit codes, C and diagnostics matched. Medians include process startup and output capture. RSS comes from a separate invocation per successful translation.

| Input | Bootstrap ms | Mixed ms | Bootstrap RSS bytes | Mixed RSS bytes |
|---|---:|---:|---:|---:|
| Scanner and syntax imports | 13.6797 | 13.4221 | 1,998,848 | 2,048,000 |
| Driver | 2.9953 | 3.0390 | 1,785,856 | 1,835,008 |
| Unknown name E007 | 1.8662 | 1.8395 | | |
| Type mismatch E010 | 1.7113 | 1.7847 | | |

Scanner translation fell 0.2576 ms and driver translation rose 0.0437 ms. Both peaks rose 48 KiB. Neither change reaches the review thresholds. Separate profiled runs counted 390 collection and 1,166 body allocation requests for 110,032 bytes across seven scanner inputs. The 12,226-byte driver had 64 and 171 requests respectively. These counts cover the shared declaration allocator. The frozen compiler lacks per-phase counters. Concurrent work, shared C passes and two small translation units limit conclusions about parity. These measurements exclude native linking and do not justify changing defaults.

`make bench BASELINE=/absolute/path/to/0.23.0/arnie` validated all outputs without timing warnings. Nine-round medians in ms before and after were 3.4708 and 3.5126 for checking 4,000 names, 10.7076 and 10.7284 for formatting, 37.6453 and 37.3578 for native build and 10.2360 and 10.2286 for execution. Large check peak RSS rose from 2,441,216 to 2,457,600 bytes. Compiler size rose from 558,200 to 558,696 bytes. Both generated 8,204 C bytes. One optimized run of `sh tests/milestones/0.23.1.sh "$PWD/build/arnie"` took 0.08 s.

One run of `make sanitize` took 66.92 s. The following `make verify` took 46.85 s including rebuild. Both passed the shell checks and 45 Python tests. The interpolation probe retained its existing memcpy redefinition warning. The rebuilt compiler matched the measured executable byte for byte.

An additional Python subprocess loop over the 50 top-level examples/*.arn files took 0.27 s. Compare the frozen bootstrap's emit-c stdout with the candidate's emit-c stdout using --profile, require successful exits, parse each profile and check that source_bytes covers at least the entry file size. All 50 translations matched.

## 0.23.2 · Component identity

On Darwin arm64 with Apple Clang 21.0.0, `make bench BASELINE=/absolute/path/to/0.23.1/arnie` validated outputs without timing warnings. Nine-round medians in ms before and after were 3.2955 and 3.3389 for checking 4,000 names, 9.8901 and 9.8857 for formatting, 36.0879 and 35.4783 for native build and 9.6976 and 9.6209 for execution. Both compilers generated 8,204 C bytes and reached 2,457,600 bytes peak RSS on the large check. These workloads measure existing operations. They exclude the new identity query.

One run of `sh tests/milestones/0.23.2.sh "$PWD/build/arnie"` took 0.06 s on the optimized compiler. The shell suite and 47 Python tests passed under `make sanitize` (72.37 s) and the subsequent `make verify` (45.74 s including rebuild). The existing probe warning about memcpy redefinition remains. The rebuilt compiler matched the measured binary byte for byte.

## 0.23.3 private driver calls

On Darwin arm64 with Apple Clang 21, `make bench BASELINE=/path/to/0.23.2/arnie` validated outputs and reported no review warnings. Over nine paired samples, the 4,000-binding check median was 3.3413 ms (MAD 0.0390) before and 3.3231 ms (MAD 0.0635) after. Native build medians were 37.0797 and 36.3790 ms. Generated C stayed at 8,204 bytes. Compiler size grew from 558,696 to 576,936 bytes. These workloads measure ordinary builds and exclude private translation. Use `python3 tests/driver_ir.py build/arnie` to check the ABI separately.

With the optimized build during local verification, three runs timed with `/usr/bin/time -p` took 0.09, 0.09 and 0.08 s for `sh tests/milestones/0.23.3.sh "$PWD/build/arnie"` and 0.33, 0.34 and 0.32 s for `python3 tests/driver_ir.py build/arnie`. These wall times include compiling, linking and running the generated programs. Both tests run under `make verify`.

## 0.23.4 · Scalar module graphs

On Darwin arm64 with Apple Clang 21 at -O2, `make bench BASELINE=/path/to/0.23.3/arnie` validated outputs without timing warnings. Nine alternating samples after warmup gave these medians in milliseconds.

| Workload | 0.23.3 | 0.23.4 |
|---|---:|---:|
| Check 4,000 bindings | 3.3468 | 3.2599 |
| Format check 4,000 bindings | 9.7708 | 10.0017 |
| Native build | 35.9858 | 35.8135 |
| Integer recurrence | 9.7459 | 9.7491 |

Large check peak RSS went from 2,441,216 to 2,457,600 bytes. Both versions generated 8,204 C bytes. These workloads cover ordinary builds. The previous emit-ir rejects multiple files, so there is no comparable baseline for graph emission. Run `python3 tests/module_ir.py build/arnie` to compare actual program output with the native backend and check deterministic generation and managed cleanup.

On the same host, one run of `/usr/bin/time -p make sanitize` took 67.75 seconds. The following `/usr/bin/time -p make verify` took 50.50 seconds including the optimized rebuild. Both passed the shell checks and 47 Python unit tests. The rebuilt compiler matched the benchmark executable byte for byte.

## 0.23.5 · Record and enum lowering

On Darwin arm64 with Apple Clang 21 and -O2, `make bench BASELINE=/path/to/0.23.4/arnie` validated output without timing warnings. Medians in milliseconds include startup on a shared host with concurrent tests over nine alternating samples after warmup.

| Workload | 0.23.4 | 0.23.5 |
|---|---:|---:|
| Check 4,000 bindings | 3.4542 | 3.4735 |
| Format check 4,000 bindings | 10.4914 | 10.7123 |
| Native build | 37.6378 | 37.9154 |
| Integer recurrence | 10.3130 | 10.2846 |

Compiler size rose from 577,000 to 631,224 bytes. Large check peak RSS rose from 2,457,600 to 2,473,984 bytes. Both generated 8,204 C bytes. These workloads cover ordinary builds. The previous emit-ir rejects the aggregate program, so these measurements cannot compare dispatch costs.

One optimized run timed with `/usr/bin/time -p` took 0.09 s for `sh tests/milestones/0.23.5.sh "$PWD/build/arnie"` and 0.46 s for `python3 tests/aggregate_ir.py build/arnie`. The latter includes malformed graphs, formatter checks, deterministic output, native compilation, execution and ARC checks for both backends.

For the [envelope example](./guide.html#match-a-record-field), run the guide commands once with emit-ir and once with emit-c, measuring the C file with `wc -c`. The verified path emitted 5,577 bytes and recorded six retains and seven releases. The bootstrap path emitted 9,068 bytes and recorded three retains and four releases. Both printed hi! and 7, allocated one object and finished with zero live bytes. The extra ARC work reflects the cost of securing aggregate temporaries and projections before releasing their inputs.

A clean export of d5e0877 took 72.62 seconds for `/usr/bin/time -p make sanitize` and 49.09 seconds for the following `/usr/bin/time -p make verify` including rebuild. Both passed the shell suite and 47 Python unit tests. The interpolation probe retained its existing memcpy warning. The rebuilt compiler matched the benchmark binary byte for byte.

## 0.23.6 checked results

On Darwin arm64 with Apple Clang 21 and `-O2`, run `make bench BASELINE=/absolute/path/to/0.23.5/arnie`. Nine alternating samples per compiler passed output validation without timing warnings. These ordinary workloads ran alongside test jobs. They do not measure IR throughput because 0.23.5 rejects the checked pair.

| Median ms | 0.23.5 | 0.23.6 |
|---|---:|---:|
| Check 4,000 bindings | 3.6502 | 3.5837 |
| Format 4,000 bindings | 10.2795 | 10.8842 |
| Native build | 41.6433 | 40.9756 |
| Integer recurrence | 10.7690 | 10.7888 |

Both compilers emitted 8,204 C bytes and reached 2,473,984 peak resident bytes on the large check. Compiler size grew from 631,224 to 666,952 bytes.

For [checkedpair.arn](./guide.html#check-a-pair), repeat the guide commands with `emit-ir` and `emit-c`, adding `-fsanitize=address,undefined` to cc and running `wc -c build/pair.c`. Verified IR produced 8,486 C bytes, 34 retains and 37 releases. The bootstrap produced 10,136 bytes, 10 retains and 13 releases. Both allocated three objects and finished with zero live bytes. Packing results and projecting individual fields adds ARC traffic.

With the optimized compiler, `/usr/bin/time -p sh tests/milestones/0.23.6.sh "$PWD/build/arnie"` took 0.23 s and `/usr/bin/time -p python3 tests/results_ir.py build/arnie` took 1.19 s. These single runs include compilation and execution. The second also checks malformed inputs, deterministic output, formatting, ordered calls, early returns and generated C under both sanitizers.

A clean export of 7082470 took 79.40 s for `/usr/bin/time -p make sanitize` and 46.92 s for the following `/usr/bin/time -p make verify`. Both passed the integration suite and 47 Python unit tests. The optimized binary matched the benchmark compiler byte for byte. The extended ordering and tail-call test in 46bdba7 also passed separately with both compilers.

## 0.23.7 · Lists and iteration

On Darwin arm64 with Apple Clang 21 at -O2, `make bench BASELINE=/absolute/path/to/0.23.6/arnie` validated outputs with no timing warnings. Nine alternating rounds after warmup produced these medians on a shared host.

| Median ms | 0.23.6 | 0.23.7 |
|---|---:|---:|
| Check 4,000 bindings | 3.4053 | 3.3828 |
| Format 4,000 bindings | 9.8613 | 9.8582 |
| Native build | 35.5441 | 35.4031 |
| Integer recurrence | 9.6780 | 9.6949 |

Large check peak RSS remained at 2,473,984 bytes and compiler size from 666,952 to 704,024 bytes. Both emitted 8,204 C bytes. These ordinary workloads exclude IR iteration, which the previous compiler rejects.

One optimized run timed with `/usr/bin/time -p` took 0.08 s for `sh tests/milestones/0.23.7.sh "$PWD/build/arnie"` and 2.93 s for `python3 tests/lists_ir.py build/arnie`. The second includes generated C under address and undefined behavior sanitizers, 50,000 managed elements and failing bounds probes on both backends. A separate instrumented run counted zero outstanding allocations for strings, list headers and backing arrays. The test also checks source order and rejects malformed instruction signatures.

The [snapshot example](./guide.html#iterate-over-a-snapshot) emitted 9,687 C bytes as measured by `wc -c build/snapshot.c`. ARC reported one allocation, 17 retains, 18 releases and zero live bytes. These counters track the managed string in the ticket, excluding list buffers.

At 381db34, `/usr/bin/time -p make sanitize` took 78.39 s and the subsequent `/usr/bin/time -p make verify` took 53.26 s including rebuild. Both passed the integration suite and 47 Python unit tests. The interpolation probe retained its existing memcpy macro warning. The optimized binary matched the benchmark compiler byte for byte. `make self-profile` confirmed translation parity with the frozen bootstrap.

## 0.23.8 map lookup and growth

On Darwin arm64 with Apple Clang 21 and `-O2`, `make bench BASELINE=/absolute/path/to/0.23.7/arnie` validated outputs over nine paired samples per workload. Both compilers emitted 8,204 bytes for the native benchmark. These ordinary compiler workloads exclude the new IR path.

| Median in ms | 0.23.7 | 0.23.8 |
|---|---:|---:|
| Check 4,000 bindings | 3.2479 | 3.4081 |
| Format 4,000 bindings | 10.1205 | 10.1216 |
| Native build | 35.3937 | 35.3148 |
| Integer recurrence | 9.6010 | 9.5750 |

Compiler size went from 704,024 to 722,920 bytes and peak RSS on the large check from 2,473,984 to 2,441,216 bytes. No timing warnings were reported.

With `/usr/bin/time -p`, `sh tests/milestones/0.23.8.sh "$PWD/build/arnie"` took 0.08 s and `python3 tests/maps_ir.py build/arnie` took 1.03 s. The latter includes compilation, sanitizer runs, formatter checks and diagnostic comparisons. Both emitters produced 14 table growths across the fixture, 10,277 bucket probes and a maximum of five probes per search. Ten growths belong to the string table, which starts at capacity four and doubles through 2,048 for the 1,025th entry. The keys grow by one byte per insertion, so hashing alone visits a quadratic number of bytes. The counts describe this input.

Both paths allocated 1,029 managed objects. Native execution recorded 7,177 retains and 8,206 releases. IR recorded 7,188 retains and 8,217 releases. Both finished with zero live bytes and zero outstanding allocations including keys, table storage and buckets.

At 101528f, `make sanitize` took 81.13 s and the following `make verify` took 80.64 s including the optimized rebuild. These elapsed times are single observations.

The interpolation probe retained its existing memcpy macro warning. `make self-profile` confirmed translation parity with the frozen bootstrap.

## 0.23.9 · Byte and string operations

On Darwin arm64 with Apple Clang 21 at `-O2`, `make bench BASELINE=/path/to/0.23.8/arnie` at 81216e5 validated output without timing warnings. The medians cover nine alternating samples per compiler after warmup on a shared machine with concurrent tests. These workloads exercise ordinary builds. The previous verified emitter rejects byte indexing, so they cannot establish a speedup for that operation.

| Median in ms | 0.23.8 | 0.23.9 |
|---|---:|---:|
| Check 4,000 bindings | 3.3916 | 3.3315 |
| Format 4,000 bindings | 10.3202 | 10.4963 |
| Native build | 37.4368 | 37.6669 |
| Integer recurrence | 10.3573 | 10.3507 |

Compiler size rose from 722,920 to 743,272 bytes. Peak RSS for the large check rose from 2,441,216 to 2,457,600 bytes. Both emitted 8,204 bytes of C and 33,432-byte executables for the integer workload. `make self-profile` confirmed translation and diagnostic parity with the frozen bootstrap.

With the optimized compiler, one run timed with `/usr/bin/time -p` took 0.08 s for `sh tests/milestones/0.23.9.sh "$PWD/build/arnie"` and 2.36 s for `python3 tests/strings_ir.py build/arnie`. The latter includes formatting, deterministic emission and generated C under address and undefined behavior sanitizers. Both paths made nine managed allocations in the library test and seven for the interpolation program, finishing with zero live bytes. The [byte example](./guide.html#inspect-a-utf-8-byte) emitted 7,321 C bytes and made two allocations.

To exercise the scanner helpers directly, extract the functions from peek through spelling at 81216e5 and append a caller. This excludes file IO and the rest of the compiler.

```sh
sed -n '3,89p' src/scanner.arn > build/prefix.arn
cat >> build/prefix.arn <<'ARN'
IT'S SHOWTIME
    STAY HERE raw = bytes.encode("\"🦋\"")
    STAY HERE stop, problem = quoted(raw, 0, 0)
    TALK TO THE HAND stop
    TALK TO THE HAND problem == ""
    TALK TO THE HAND spelling(raw, 1, stop - 1)
ARN
for mode in emit-ir emit-c
do
    build/arnie "$mode" build/prefix.arn > build/prefix.c
    cc -std=c17 -DARNIE_ARC_STATS -fsanitize=address,undefined build/prefix.c -o build/prefix
    build/prefix
    wc -c build/prefix.c
done
```

Both programs printed 6, AFFIRMATIVE and 🦋 on separate lines. Both made one allocation and released all storage. Verified IR emitted 22,818 C bytes and recorded four retains and five releases. The native path emitted 23,385 C bytes and recorded three retains and four releases.

A clean export of 81216e5 took 85.91 s for `/usr/bin/time -p make sanitize` and 69.65 s for the subsequent `/usr/bin/time -p make verify` including rebuild. Both passed the shell suite and 47 Python unit tests. The interpolation probe retained its existing memcpy redefinition warning. The rebuilt binary matched the benchmark compiler byte for byte.

## 0.23.10 · Runtime library and tooling

On Darwin arm64 with Apple Clang 21 at -O2, `make bench BASELINE=/path/to/0.23.9/arnie` at 4830c37 validated outputs with no review warnings. Nine alternating samples per compiler after warmup produced the following medians. These are ordinary compiler workloads on one shared machine. They exclude the experimental runner commands and cannot establish an I/O speedup.

| Median ms | 0.23.9 | 0.23.10 |
|---|---:|---:|
| Check 4,000 bindings | 3.3605 | 3.3380 |
| Format 4,000 bindings | 10.0149 | 9.7652 |
| Native build | 35.7067 | 35.9548 |
| Integer recurrence | 9.7706 | 9.8620 |

Compiler size grew from 743,272 to 780,600 bytes. Peak RSS for the large check went from 2,457,600 to 2,473,984 bytes. Both emitted 8,204 C bytes for the recurrence. The [file example](./guide.html#read-a-file-through-verified-ir) emitted 12,519 C bytes. Compiling with -DARNIE_ARC_STATS reported one allocation, three retains, four releases and zero live bytes.

Timed once with `/usr/bin/time -p`, `sh tests/milestones/0.23.10.sh "$PWD/build/arnie"` took 0.09 s and `python3 tests/runtime_ir.py build/arnie` took 3.42 s. These include generated program compilation. The second command checks sanitized programs, binary transfers across the 65,536-byte chunk boundary, cleanup, status, stderr and the runner contract.

A separate optimized run of `python3 tests/runtime_names.py build/arnie` took 0.32 s including both project runners and a deliberately failing imported test. To check examples, run emit-ir on each top-level examples/*.arn, compile successful translations with cc -std=c17 and compare execution in the repository root with the matching tests/output/*.txt. All 58 successful translations returned zero, wrote no stderr and matched exactly. interfaces.arn was rejected at the implementation declaration.

One run of `/usr/bin/time -p make sanitize` took 107.60 s. The following `/usr/bin/time -p make verify` took 74.42 s including rebuild. Both passed the integration suite and 47 Python unit tests. The interpolation probe retained its existing memcpy redefinition warning. The rebuilt binary matched the benchmark compiler byte for byte. `make self-profile` confirmed translation and diagnostic parity with the frozen bootstrap.

## 0.23.11 independent checking

On macOS ARM64 with Apple Clang and -O2, run `make bench BASELINE=/absolute/path/to/0.23.10/arnie`. The paired nine-sample run validated outputs and reported no timing warnings. These measurements cover the ordinary commands. Other verification jobs were running on the same host.

| Median ms | 0.23.10 | 0.23.11 |
|---|---:|---:|
| Check 4,000 bindings | 3.4150 | 3.3429 |
| Format 4,000 bindings | 10.2040 | 10.2699 |
| Native build | 36.4140 | 36.5993 |
| Integer recurrence | 10.1707 | 10.2740 |

Compiler size grew from 780,600 to 890,568 bytes. Both compilers emitted 8,204 C bytes and used 2,473,984 peak resident bytes on the large check. The candidate took 1.324 times as long to check 4,000 names as 2,000.

For the opt-in path, time child processes with Python time.perf_counter, capturing both streams. Alternate order after one warmup and take the median of nine runs on the same 0.23.11 sources. For src/scanner.arn, 0.23.10 check took 4.811 ms and 0.23.11 check-arnie took 34.702 ms. Both succeeded silently. For src/driver.arn, 0.23.10 driver-c took 3.574 ms including C output and 0.23.11 check-driver took 3.631 ms with no output. The driver workloads differ because the earlier compiler exposes private signatures only during translation.

One optimized run of `/usr/bin/time -p sh tests/milestones/0.23.11.sh "$PWD/build/arnie"` took 0.01 s and `/usr/bin/time -p python3 tests/project.py build/arnie` took 0.52 s. The Python suite compares all 60 top-level examples, both compiler roots, rejected sources, deterministic diagnostics and formatter round trips.

With `/usr/bin/time -p`, make sanitize on a clean source archive took 91.50 s and make verify including the optimized rebuild took 60.77 s. These runs overlapped. Both passed the integration suite and 47 Python unit tests. The existing interpolation probe still reports memcpy macro redefinition warnings.

## 0.23.12 scanner translation

On Darwin arm64 with Apple Clang 21 and default optimization, `make bench BASELINE=/path/to/0.23.11/build/arnie` at db4ae25 validated output and reported no timing warnings. Nine paired samples gave the following medians.

| Workload (ms) | 0.23.11 | 0.23.12 |
|---|---:|---:|
| Check 4,000 | 3.3554 | 3.3478 |
| Format 4,000 | 9.8770 | 10.0361 |
| Native build | 35.7354 | 35.8890 |
| Runtime | 9.7101 | 9.7010 |

Both generated 8,204 C bytes and 33,432 executable bytes. Check peak RSS was 2,473,984 bytes for both. Runtime peak RSS rose from 1,458,176 to 1,474,560 bytes.

For the scanner itself, compare `0.23.11/build/arnie emit-c src/scanner.arn` with `build/arnie scanner-ir src/scanner.arn` on the same 0.23.12 sources. Time subprocesses with Python time.perf_counter_ns, capture both streams, warm up once and alternate order over nine samples. Require success, empty stderr and deterministic C for each compiler. Median translation time rose from 27.171 to 203.603 ms and generated C grew from 979,136 to 1,452,017 bytes. This includes project checking and emission. The new path also constructs and verifies IR.

Compile each output with `cc -std=c17 -O2` and time the resulting scanners on src/scanner.arn with the same procedure. Both produced the same 92,693 token bytes. Medians were 3.070 and 2.879 ms respectively. Both series declined substantially during sampling, so these measurements do not establish a runtime improvement. Run `python3 tests/scanner_ir.py build/arnie` to compare spans and failures across the corpus.

With the optimized compiler at f02ff5e, time each command using Python time.perf_counter around subprocess.run with check=True. After one warmup per command, five successful runs gave these wall-clock costs, including C compilation and process startup.

| Test | Median (s) | Range (s) |
|---|---:|---:|
| `sh tests/milestones/0.23.12.sh "$PWD/build/arnie"` | 0.554 | 0.554–0.568 |
| `python3 tests/scanner_ir.py build/arnie` | 2.260 | 2.247–2.272 |

The 47-test Python discovery step took 14.043 s during optimized verification and 15.882 s during sanitizer verification in one run each. These figures exclude the preceding shell and integration tests. Total suite wall time was not recorded.

## 0.23.13 driver translation

On Darwin arm64 with Apple Clang 21 and default optimization at cc4670d, `make bench BASELINE=/path/to/0.23.12/build/arnie` validated outputs and reported no timing warnings. Nine alternating samples per compiler gave these medians.

| Workload (ms) | 0.23.12 | 0.23.13 |
|---|---:|---:|
| Check 4,000 | 3.3653 | 3.2865 |
| Format 4,000 | 9.9022 | 9.9124 |
| Native build | 35.7909 | 35.7571 |
| Runtime | 9.6922 | 9.6479 |

Both produced 8,204 C bytes and 33,432 executable bytes. Check peak RSS was 2,473,984 bytes on both. Runtime peak RSS rose from 1,458,176 to 1,474,560 bytes. Early runtime samples were higher for both compilers. These observations do not establish a speedup.

For the driver, time `0.23.12/build/arnie driver-c src/driver.arn` and `build/arnie driver-project-ir src/driver.arn` on the same 0.23.13 sources. Use Python time.perf_counter_ns around subprocess.run with captured streams, one warmup per compiler and nine alternating pairs. Require status zero, empty stderr and stable C bytes within each series. Median translation took 3.056 ms for the bootstrap path and 8.901 ms for the experimental path, which includes project checking and IR verification. Generated C grew from 49,704 to 69,429 bytes. Linking is excluded.

Using the same timer with the optimized compiler, one warmup and five successful runs per test gave the following wall times including compilation and process startup.

| Test | Median (ms) | Range (ms) |
|---|---:|---:|
| `sh tests/milestones/0.23.13.sh "$PWD/build/arnie"` | 48.681 | 48.153–49.057 |
| `python3 tests/driver_project_ir.py build/arnie` | 4,180.293 | 4,147.690–4,208.907 |

The second test requires byte-identical regeneration of both units in isolation, checks the linked driver against the normal compiler and exercises private ABI boundaries. Single runs under `/usr/bin/time -p` took 113.01 s for `make sanitize` and 81.22 s for the following `make verify`. Their 47-test Python discovery steps took 16.848 s and 14.079 s respectively.

## 0.23.14 independent compiler build

On Darwin arm64 with Apple Clang 21 and -O2, run `make bench BASELINE=/absolute/path/to/0.23.13/build/arnie`. These paired medians include startup. The raw report at revision 18d9307 had no warnings. Other verification was active on this host, so small timing differences are inconclusive.

| Default workload | 0.23.13 (ms) | 0.23.14 mixed (ms) |
|---|---:|---:|
| Check 500 | 1.9279 | 1.8388 |
| Check 1,000 | 2.1457 | 2.0583 |
| Check 2,000 | 2.5500 | 2.6318 |
| Check 4,000 | 3.3596 | 3.4164 |
| Format 4,000 | 10.3244 | 10.3995 |
| Native build | 36.6087 | 37.0665 |
| Runtime | 9.9636 | 9.9462 |

Both emitted 8,204 bytes of C and a 33,432-byte executable. Peak check RSS was 2,473,984 bytes on both. Runtime peak RSS rose from 1,458,176 to 1,474,560 bytes. The mixed compiler grew from 890,936 to 923,992 bytes with the embedded host. The independent executable was 903,000 bytes.

### Historical coverage

After `make independent`, run every milestone in the checkout and record each exit status, including failures.

```sh
for compiler in build/arnie build/independent; do
    for test in tests/milestones/*.sh; do
        status=0
        sh "$test" "$PWD/$compiler" || status=$?
        printf '%s %s %s\n' "$compiler" "$test" "$status"
    done
done
```

The mixed build passed all 60. The independent build passed 36 of the 59 earlier tests. It also lacks the mixed-only independent-host export used to create the compiler in the 0.23.14 link test. The previous failures group by first unmet assertion.

| Reason | Milestones |
|---|---|
| Unsupported command or option | 0.3.1, 0.3.4, 0.4.1, 0.7.2, 0.7.3, 0.14.1–0.14.3, 0.18.1, 0.22.0, 0.22.1, 0.23.1 |
| JSON or diagnostic text | 0.3.2, 0.6.1, 0.7.1, 0.8.2, 0.13.0, 0.18.0 |
| Native switch shape, C leak injection, storage counters or bootstrap C equality | 0.5.1, 0.8.1, 0.10.1, 0.23.0 |
| Interface implementation outside IR | 0.12.1 |

No program output mismatch or crash was observed before those failures. Later assertions in a failing script may remain untested. The differential test checks all 63 top-level examples and compares formatter previews. It requires golden execution output for 62 and an explicit lowering rejection for interfaces.arn. It also verifies repeated translation of both roots and compares rejected imports across check, run and IR commands.

### Translation and test costs

Using Python time.perf_counter around subprocess.run, warm both compilers once and alternate execution order over nine pairs. Capture both streams and require success, empty stderr and stable output within each series. Compare 0.23.13 with build/independent on the same sources.

| Command | 0.23.13 median (ms) | Independent median (ms) |
|---|---:|---:|
| check examples/linked.arn | 1.597 | 1.612 |
| emit-c examples/linked.arn | 1.960 | 2.445 |
| scanner-ir src/scanner.arn | 212.439 | 233.381 |

The independent path took longer on both translations. The small program generated 8,070 and 2,460 C bytes respectively using different emitters. Scanner translations matched byte for byte at 1,455,598 bytes. These measurements exclude native linking.

One warmup and three timed optimised runs with the same clock gave these wall times, including compilation and child startup.

| Test | Median (ms) | Range (ms) |
|---|---:|---:|
| `sh tests/milestones/0.23.14.sh "$PWD/build/arnie"` | 718.808 | 712.645–723.571 |
| `python3 tests/independent.py build/arnie build/independent` | 6,113.327 | 6,092.926–6,287.279 |

Single runs under `/usr/bin/time -p` took 148.19 s for `make sanitize` and 87.94 s for the following `make verify`. Python discovery ran 47 tests in 18.268 s and 14.388 s respectively. The additional imported-project assertions also ran separately against the sanitized compiler.

## Benchmark inputs for both grammars

At af22cc5, the uppercase compiler rejected the legacy identifiers in the earlier benchmark fixtures. The driver generates `X0` through `X3999`, `STATE` and `N` for uppercase input. The legacy workloads retain the exact bytes used in 0.23.15. Both kernels execute 3,000,000 iterations and must print the same Python-computed answer. Both grammars retain every live binding and read them in declaration order.

On Darwin arm64 with Apple Clang 21.0.0 and `-O2`, each comparison ran three times with nine alternating timed samples per task after warm-up. These are ranges of medians in milliseconds against the same 0.23.15 build. [Download the six reports](./naming-benchmarks.json) for input hashes, compiler hashes, all samples, MAD, sizes, RSS and warnings.

| Workload | 0.23.15 paired with uppercase | Staged uppercase | 0.23.15 paired with legacy | Ordinary legacy |
|---|---:|---:|---:|---:|
| Check 4,000 bindings | 3.32–3.47 | 10.85–11.01 | 3.37–3.40 | 9.61–9.97 |
| Check formatting | 10.02–10.09 | 19.41–19.51 | 9.93–10.39 | 16.92–17.11 |

Every staged run flagged all four check sizes and formatting. The ordinary candidate flagged the three larger check sizes and formatting. No native build or runtime timings triggered warnings. The staged 2,000-to-4,000 ratio ranged from 1.759 to 1.791. Peak RSS for checking 4,000 bindings grew from 2,473,984 bytes to 4,718,592–4,767,744 bytes in the staged build and 4,685,824 bytes in the ordinary candidate. Both cross the memory review threshold. The staged build links both grammars, and these comparisons do not isolate the cost of spelling changes.

To repeat from a clean checkout with local tag `v0.23.15`, use new output directories under `build`. The staged compiler uses the same optimized link as the complete candidate rehearsal.

```sh
make
mkdir build/bench-previous build/bench-work
git archive v0.23.15 | tar -xf - -C build/bench-previous
make -C build/bench-previous
python3 -B tools/target.py --self-host --choices tools/target/scanner-names.json -o build/bench-reviewed
PYTHONPATH=tools python3 -B -c 'from pathlib import Path; import candidate_checkout as c; c.stage(Path("build/bench-work/compiler").resolve(), Path("build/bench-reviewed").resolve())'
cp tools/bench.py build/bench-work/compiler/tools/
for i in 1 2 3; do
    make -C build/bench-work/compiler bench BASELINE="$PWD/build/bench-previous/build/arnie"
    cp build/bench-work/compiler/build/performance.json "build/uppercase-$i.json"
done
for i in 1 2 3; do
    make bench BASELINE="$PWD/build/bench-previous/build/arnie"
    cp build/performance.json "build/legacy-$i.json"
done
```

## Self-hosted default candidate

### Assignment and checked results

Compare 47d3f9f and a36d250 on Darwin ARM64 with identical source files from a36d250. Each program declares N integers and adds them to a mutable total one at a time. The guarded workload also binds two results and an error before the declarations and uses both results after checking the error. Generate an input with `PYTHONPATH=tests python3 -B -c 'from test_guard_work import workload; print(workload(400, True), end="")' > build/updates.arn`. Replace `True` with `False` for the scalar version.

Compile each seed with `cc -std=c17 -DARNIE_ARC_STATS seed/scanner.c -o build/measure` and run `build/measure check-arnie . build/updates.arn`. These string and byte allocation counts finished with zero live objects. At 400 scalar updates the former guard lookup alone built 160,800 keys. The new checker skips unrelated names.

| Updates | Scalar before | Scalar after | Guarded before | Guarded after |
|---|---:|---:|---:|---:|
| 100 | 12,159 | 1,859 | 15,045 | 3,560 |
| 200 | 44,259 | 3,659 | 49,645 | 6,660 |
| 400 | 168,459 | 7,259 | 178,845 | 12,860 |
| 800 | 656,859 | 14,459 | 677,245 | 25,260 |

For the scanner project, pass `check-arnie . src/scanner.arn` followed by one `syntax PATH` pair per sorted `src/syntax/*.arn`. Allocations fell from 285,606 to 234,557. Run `python3 -B -m unittest discover -s tests -p test_guard_work.py` to check scaling, branch and loop invalidation, sibling scopes and diagnostic spans. Shared map updates and joins can still depend on the number of live bindings.

At 6f5581d, warm up each optimized compiler once, then rotate their order across twelve rounds of `check FILE`. Require success and identical output streams. Median elapsed times in milliseconds include process startup. The mixed program is generated in the next section.

| Input | 0.23.15 | 47d3f9f | Candidate |
|---|---:|---:|---:|
| 400 scalar updates | 1.77 | 6.31 | 2.49 |
| 400 updates with a checked call | 1.76 | 6.68 | 2.73 |
| 800 scalar updates | 2.12 | 18.71 | 3.57 |
| 800 updates with a checked call | 2.02 | 19.44 | 4.00 |
| Scanner project | 6.17 | 26.86 | 25.37 |
| Mixed program | 2.19 | 5.69 | 5.68 |

Run `make bench BASELINE=/absolute/path/to/older/arnie` three times per baseline, alternating baselines. Verify compiler hashes, revision and nine samples per task. The standard binding workload contains no assignments. Its median of three check medians at 4,000 bindings was 9.65 ms against 9.74 ms for 47d3f9f. Formatting took 16.86 ms against 16.98 ms. No warnings appeared against 47d3f9f. Paired with 0.23.15, checking took 9.65 ms against 3.45 ms and formatting took 16.65 ms against 10.25 ms. Each comparison with the release warned on checks at 1,000, 2,000 and 4,000 bindings and on formatting at 4,000.

### Token spellings and identifier reads

Compare 33c331a with 7f4aae2 using the same files from 7f4aae2 on Darwin ARM64. Compile each seed scanner separately with `cc -std=c17 -O0 -DARNIE_ARC_STATS`. Pass `check-arnie . FILE`, appending one `syntax PATH` pair per sorted `src/syntax/*.arn` for the scanner project. The counters below cover strings and bytes. Each run finished with zero live objects in these counters.

| Input | Allocations before | Allocations after | Retains before | Retains after |
|---|---:|---:|---:|---:|
| `tools.bench.names(4000)` | 92,046 | 44,045 | 1,920,830 | 420,762 |
| Mixed program | 60,908 | 40,120 | 821,227 | 271,301 |
| Scanner project | 368,478 | 284,898 | 4,244,640 | 1,569,901 |

Grouping string allocations by the recorded source line and byte range showed 20,001 slices for fixed spellings and 40,000 for lexemes on the binding workload. Reusing tags removed the first group. Selecting the project path earlier, forwarding the identifier to the checked-result guard and filtering possible public host names reduced the second to 20,000 and avoided 8,000 host keys. Binding locations, hash keys and other dynamically constructed names still allocate.

Run `python3 -B -m unittest discover -s tests -p test_scanner_storage.py`. Before the change, repeating a CRLF expression 512 times raised allocations before parsing from 17 to 5,638. This count now stays constant. The second regression bounds allocations for 256 bindings and reads at two later phase boundaries. It previously counted 2,854 during body checking and 1,794 in the remaining layout work.

Generate the mixed input with Python 3. It combines records, calls, branch scopes, interpolation, lists and mutation. Running it prints `66304`.

```python
from pathlib import Path
Path("mixed.arn").write_text("""WHAT'S IN THIS Item
    units: int
    price: int

LEARN IT WELL cost(item: Item) int
    TAKE IT BACK item.units * item.price

IT'S SHOWTIME
    LIQUID METAL total = 0
""" + ''.join(f'''    WHAT IF THIS IS A DREAM total >= 0
        STAY HERE item = Item(units = {i+1}, price = 2)
        STAY HERE amount = cost(item)
        STAY HERE names = ["item {{item.units}}", "spare"]
        total += amount + list.length(names)
''' for i in range(256)) + '    TALK TO THE HAND total\n')
```

At 00b408c, run `make bench BASELINE=/absolute/path/to/older/arnie` six times per baseline, alternating baselines. Validate both executable hashes, revision and nine samples per task in each report. These are medians of the six reported medians, in milliseconds. The second round was slower on both sides of the 33c331a comparison (16.12 and 14.15 ms for checking 4,000 bindings). All rounds are included.

| Operation | 33c331a | Candidate paired with 33c331a | 0.23.15 | Candidate paired with 0.23.15 |
|---|---:|---:|---:|---:|
| Check 500 bindings | 3.05 | 2.82 | 1.90 | 2.79 |
| Check 1,000 bindings | 4.09 | 3.66 | 2.17 | 3.87 |
| Check 2,000 bindings | 6.43 | 5.54 | 2.66 | 5.92 |
| Check 4,000 bindings | 11.69 | 9.74 | 3.52 | 9.84 |
| Format 4,000 bindings | 19.93 | 17.92 | 10.88 | 18.17 |

No timing warnings appeared against 33c331a. Comparing with 0.23.15 still warned on checking 2,000 and 4,000 bindings and formatting 4,000 every time. Five of the six reports also warned on checking 1,000.

For end-to-end times, run `check FILE` and `fmt FILE --check` on each optimized executable once to warm up, then rotate the starting executable across twelve rounds. Require zero exit status and matching stdout and stderr. Each cell gives median check / format times in milliseconds. The small example shows no consistent improvement.

| Input | 0.23.15 | 33c331a | Candidate |
|---|---:|---:|---:|
| `src/scanner.arn` | 5.85 / 6.89 | 30.76 / 31.76 | 26.12 / 27.06 |
| Mixed program | 2.21 / 4.25 | 6.76 / 8.83 | 5.89 / 8.05 |
| `examples/signal.arn` | 1.49 / 1.65 | 1.59 / 1.87 | 1.62 / 1.87 |

### Borrowed parameters

Compare ed9f956 and ab6c224 on Darwin ARM64 using the same input files from ab6c224. Both use the ordinary optimized build. Run `make bench BASELINE=/absolute/path/to/older/arnie` to alternate the two compilers after warmup. Inspect all nine samples per metric and the compiler hashes in `build/performance.json`. The compiler from the released 0.23.15 tag remains the separate promotion baseline.

Compile each revision’s `seed/scanner.c` with `cc -std=c17 -O0 -DARNIE_ARC_STATS`. Generate a source file with `tools.bench.names(4000)`. Run each scanner as `scanner check-arnie . FILE`. For the compiler source, pass `check-arnie . src/scanner.arn` followed by a separate `syntax PATH` pair for each file in `src/syntax/*.arn`, sorted by name. Both builds reported zero live objects and zero live bytes.

| Input | String and byte allocations | Retains before | Retains after | Releases before | Releases after |
|---|---:|---:|---:|---:|---:|
| 4,000 bindings | 92,046 | 5,464,570 | 1,920,830 | 5,556,616 | 2,012,876 |
| Scanner and imported syntax files | 370,799 | 12,156,048 | 4,265,401 | 12,526,847 | 4,636,200 |

Allocation counts stayed constant. The reduction comes from borrowing caller-owned values and projections. Run `python3 -B -m unittest discover -s tests -p test_parameter_lifetime.py` for sanitizer checks covering temporary owners, replacement, aliases, self-tail calls and multiple results.

Three paired benchmark reports per baseline gave these ranges of elapsed medians in milliseconds. No timing warnings appeared against ed9f956. All four binding checks and formatting still warned against the release.

| Operation | ed9f956 | Candidate paired with ed9f956 | 0.23.15 | Candidate paired with 0.23.15 |
|---|---:|---:|---:|---:|
| Check 4,000 bindings | 15.49–15.62 | 11.25–11.47 | 3.43–3.55 | 11.10–11.27 |
| Format 4,000 bindings | 22.75–23.00 | 18.56–18.99 | 10.11–10.18 | 18.51–18.73 |

For a second workload, warm each executable once, alternate order for eleven rounds and compare status and both output streams. Checking `src/scanner.arn` fell from 38.90 to 30.86 ms and `fmt src/scanner.arn --check` fell from 40.17 to 31.89 ms. On the much smaller `examples/signal.arn`, checking was 1.66 and 1.62 ms and formatting was 1.89 and 1.94 ms. No improvement is established for small files.

### Sibling scopes

Compare 0833369 and d53a46b on Darwin ARM64 with `-O2`. Generate inputs using `siblings(n)` in `tests/test_scope_cost.py`. Each of n sibling branches reads one of n outer bindings, declares a local and reads it. Warm each compiler once per command, then alternate execution order over nine paired runs. Capture both streams. Require successful exits, empty stderr, identical resolver listings and empty check output. These are elapsed medians in milliseconds.

| Outer names and branches | Resolve before | Resolve after | Check before | Check after |
|---:|---:|---:|---:|---:|
| 128 | 4.3723 | 2.5928 | 9.3228 | 2.6879 |
| 256 | 9.5514 | 3.0864 | 32.7010 | 4.0274 |
| 512 | 34.5968 | 4.6002 | 148.6332 | 7.6552 |

Run `python3 -B -m unittest discover -s tests -p 'test_scope*.py'` for deterministic allocation checks. Between project entry and body checking, the generated scanner requested 225,869, 431,231 and 842,077 bytes, down from 5,103,413, 19,967,591 and 79,007,045. It made 1,024 name comparisons on the largest example with either compiler.

These are cumulative storage requests. At 512 branches the separate body phase fell from 128,085,579 to 17,253,561 requested bytes. Branches that insert a local still copy the shared type environment, so total body bytes can still grow quadratically. The second test isolates read-only branches. The frame stack copies descriptors in proportion to nesting depth. These measurements keep depth fixed. A separate build of `seed/scanner.c` with `-fsanitize=address,undefined -DARNIE_ARC_STATS` reported zero live objects after both `resolve . FILE` and `check-arnie . FILE` on the 512-branch input.

### Repeated reads and scalar bindings

Compare 8b129c3 and 4db2e3b on macOS ARM64 with `-O2`. Generate each input with `tools.bench.names(n)`. For the repeated case append `"    STAY HERE _ = x0\n" * n`. Warm each compiler once, then alternate which runs first in eleven rounds of `check`. Require exit zero and empty stdout and stderr. These local medians compare two revisions of the candidate. The released baseline still checks 4,000 bindings in about 3.4 ms.

| Input | Before (ms) | After (ms) |
|---|---:|---:|
| 4,000 active bindings | 17.400 | 15.665 |
| 2,000 active bindings plus 2,000 repeated reads | 54.750 | 11.648 |

Run `python3 -B -m unittest discover -s tests -p test_checker_work.py` to measure storage without a timing threshold. The generated scanner’s observer records successful allocation requests between exported function calls. With 4,000 names, parsing through token expansion requested 104 bytes, down from 3,145,448. Resolution and declaration checks made 52,221 requests, down from 60,221. Body checking made 48,046 requests, down from 108,046. With 2,000 extra reads of the same binding, resolution and declaration checks requested 1,592,921 bytes, down from 132,986,403. These are cumulative requests, including temporary objects and growth.

### Parallel emission

At 30e46cb, run `python3 tests/jobs_pair.py /absolute/path/to/v0.23.15/build/arnie build/arnie`. Each graph has 16 libraries with 500 discarded sums apiece. The test alternates order after one warmup, runs nine rounds per setting and checks each executable prints 16. The table shows median build times in milliseconds on Darwin arm64. Other verification ran on this host during the measurement.

| Graph | 0.23.15 serial | Candidate serial | Two workers | Four workers |
|---|---:|---:|---:|---:|
| Chain | 68.99 | 270.69 | 279.38 | 300.32 |
| Wide | 69.35 | 273.93 | 286.94 | 312.50 |

Both graphs were slower with more workers. Every process repeats project checking and IR verification, while the native compile remains serial. Peak driver RSS reported by the harness ranged from 66,764,800 to 67,649,536 bytes for the candidate. This figure does not sum concurrent worker memory. Keep the serial default.

### Binding costs after the fix

Run `python3 -B -m unittest discover -s tests -p test_binding_cost.py` after `make`. The test instruments a disposable C translation of the scanner to count elements copied by list slices, map deletion and map insertion. At d2aa9dd the 4,000-binding fixture copied 7,998,000 list items, 7,998,000 map entries on deletion and 8,006,635 entries on insertion. The first two counts equal the sum of all shrinking prefixes from 3,999 to zero. Each new project binding also copied the growing environment. At 952e5d7 the same counts were 0, 0 and 12,727. Total copies at 500, 1,000 and 2,000 bindings were 1,975, 3,511 and 6,583.

To isolate each change, use three disposable copies of d2aa9dd. Apply only src/syntax/resolver.arn from a502f07 to the second and all three modified Arnie files to the third. Translate each scanner using v0.23.15 `scanner-ir src/scanner.arn` and compile the output with `cc -O2 -std=c17`. Run each executable with `check-arnie . FILE` on the same tools.bench.names fixture. After one warmup, measure nine runs with time.perf_counter, reversing the order each round and requiring success and empty streams. Median elapsed times in ms on Apple silicon included process startup.

| Active names | Before | Resolver change only | Both changes |
|---|---:|---:|---:|
| 2,000 | 39.811 | 24.238 | 8.421 |
| 4,000 | 168.324 | 86.072 | 15.491 |

A fresh nine-pair `make bench BASELINE=/absolute/path/to/v0.23.15/build/arnie` validated the full default compiler. Median checks for 500 through 4,000 bindings took 3.734, 5.277, 8.987 and 16.360 ms against 1.832, 2.186, 2.518 and 3.388 ms. Final doubling was 1.820×. Formatting took 23.720 versus 10.246 ms. All five timing warnings remain. Peak RSS for the large check was 6,012,928 versus 2,473,984 bytes. Native build and runtime were 35.432 and 9.622 ms against 35.048 and 9.675 ms. The candidate executable measured 936,200 bytes. These results cover a flat scope. Repeatedly closing inner scopes still rebuilds the outer name index.

### Initial measurements before the binding changes

On macOS ARM64, compare v0.23.15 with 72fb049 using `/usr/bin/time -l make` in fresh Git archives. Three alternating pairs with default -O2 flags took 4.52, 4.50, 4.45 seconds for the previous build and 9.46, 8.95, 8.67 for the candidate. Median maximum resident sizes were 251,101,184 and 283,394,048 bytes respectively. Other tests ran concurrently during part of this sample. The candidate compiles both the seed and regenerated units. The two seed files total 1,525,027 bytes.

Run `make bench BASELINE=/absolute/path/to/v0.23.15/build/arnie`. The validated nine-pair report gave these medians in milliseconds.

| Workload | Previous | Candidate |
|---|---:|---:|
| Check 500 | 1.862 | 10.522 |
| Check 1,000 | 2.098 | 18.302 |
| Check 2,000 | 2.793 | 41.538 |
| Check 4,000 | 3.638 | 174.131 |
| Format 4,000 | 10.405 | 183.714 |
| Build native | 36.494 | 36.548 |
| Run recurrence | 10.150 | 10.147 |

All four checks and formatting triggered warnings. The new project checker also validates formatted output. Its final doubling ratio of 4.192 exceeds the 2.4 target and requires investigation. Large-check peak RSS rose from 2,473,984 to 6,897,664 bytes. Runtime peak RSS changed from 1,458,176 to 1,474,560 bytes. Compiler size rose from 923,992 to 936,136 bytes. Generated C fell from 8,204 to 2,627 bytes and both native outputs measured 33,432 bytes. These measurements do not establish release readiness.

### Verifier joins

Run `python3 -B -m unittest discover -s tests -p test_verifier_joins.py`. The test compiles the actual verifier with a chain of branch diamonds and a final jump to the entry. A disposable generated C copy counts entries copied by the map runtime. The test checks growth, valid control flow and rejection of mismatched stack and ownership states.

| Blocks | Copied entries before | Copied entries after | Before (ms) | After (ms) |
| ---: | ---: | ---: | ---: | ---: |
| 1,000 | 1,010,056 | 3,060 | 15.276 | 2.538 |
| 1,999 | 4,016,122 | 6,132 | 31.790 | 3.190 |
| 4,000 | 16,040,272 | 12,276 | 107.821 | 4.855 |

For timing on macOS ARM64, compile each instrumented translation with `cc -std=c17 -O2` and pass the last block index (block count minus one). Compare 2ff8265 with d7c2c9c using one warmup pair and nine alternating pairs per size. Medians include process startup and graph construction. Remaining copies include table growth. These figures describe this verifier workload only.

## 0.23.15 independent fixed point

On Darwin arm64 with Apple Clang 21 and -O2, `make independent-check` took 45.01 s under `/usr/bin/time -p`. It built the fallback from 00e408e1479ebc18773c825faa74a0851c99e2d2 in a temporary directory. Stages 2 and 3 matched 129 artifacts, including 64 formatter previews, 63 example translations, one expected interface rejection and the 1,525,061-byte compiler bundle. Its SHA-256 was `f8d7691279edd24ebddf19ba170063d28e5ad0e84e25dad07664277bda632fe4`. Both stages passed differential checks and the invalid-root tests. The offline C link reproduced the bundle. The previous mixed compiler printed 42 for its own examples/linked.arn.

The instrumented scanner allocated 2,537,231 managed objects translating the scanner and 81,116 translating the driver. The enclosing driver added one allocation per root. All four ARC reports showed zero live objects and bytes. These counters exclude host allocations. The stage 3 rebuild took 268.367 ms at the median of three runs after validation. A separate process reported 15,040,512 bytes peak RSS.

For paired translation measurements, run the 0.23.14 independent compiler's scanner-ir and driver-project-ir commands on the candidate roots, joining the captured bytes with the [specified directives](./spec.html#independent-compiler). Compare with `build/independent rebuild-c`. Use Python time.perf_counter around subprocess.run with captured streams, one warmup and nine alternating pairs. Require successful exits, empty stderr and byte equality throughout. The median rose from 238.098 to 270.242 ms. The combined command adds temporary storage and defers publication until both roots succeed. These timings exclude linking.

After one warmup, three timed runs with the same clock gave these costs including startup.

| Test | Median (ms) | Range (ms) |
|---|---:|---:|
| `sh tests/milestones/0.23.15.sh "$PWD/build/arnie"` | 2,112.207 | 2,065.319–2,149.064 |
| `python3 tests/rebuild.py build/independent` | 257.723 | 257.139–261.221 |

Single runs of `make sanitize` and the following `make verify` took 148.50 and 117.17 s. Python discovery ran 48 tests in 16.628 and 20.016 s. Other work overlapped these runs.

At fd3fa79, `make bench BASELINE=/path/to/0.23.14/build/arnie` validated outputs and reported no warnings. Nine paired samples gave the following medians for the default mixed build. Both runtime series started with slower samples. Small differences are inconclusive.

| Workload (ms) | 0.23.14 | 0.23.15 |
|---|---:|---:|
| Check 4,000 | 3.3400 | 3.3502 |
| Format 4,000 | 9.7683 | 9.8747 |
| Native build | 35.6284 | 35.6703 |
| Runtime | 9.6597 | 9.7043 |

Both emitted 8,204 C bytes and a 33,432-byte executable. Check peak RSS stayed at 2,473,984 bytes. Runtime peak RSS rose from 1,458,176 to 1,474,560 bytes.

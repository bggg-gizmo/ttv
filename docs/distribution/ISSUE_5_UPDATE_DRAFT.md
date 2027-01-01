# Issue #5 update — review draft, not posted

The corrected executable is `20155deb720af9c12418a87eeb145e543ae3b8b6452b79820105f98d90594b47`. All six required native-plus-process gates passed. Original failed memory cancellation and the earlier thinking retry with unknown process exit remain preserved; no historical status or exit code was fabricated.

| Gate | Native checks | Process completion | Fresh load seconds | Hot total seconds |
| --- | --- | --- | ---: | ---: |
| selector-7b | PASS | observed exit 0 | — | — |
| selector-27b | PASS | observed exit 0 | — | — |
| 7b-thinking | PASS | observed exit 0 | 146.938 | 0.484 |
| 7b-no-think | PASS | observed exit 0 | 11.547 | 0.688 |
| 27b-thinking | PASS | observed exit 0 | 352.406 | 74.5 |
| 27b-no-think | PASS | observed exit 0 | 21.125 | 6.515 |


Owner installation and public assets are unchanged. Existing all-18-studio layout, FAT32 recovery and archive-audit evidence are reused. Fresh process is not controlled cold cache. Full product acceptance is not inferred. Issue #5 remains open pending explicit owner approval and verification of an actual public distribution update.

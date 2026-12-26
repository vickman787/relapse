# Every real loop run for the 3 extra holes

| Run | Hole | Result | Why rerun |
|---|---|---|---|
| 51992801145 | jinja2 GHSA-462w | failed, tuple bug | first run |
| 51992823092 | requests GHSA-9wx4 | failed, tuple bug | first run |
| 51992844613 | werkzeug GHSA-f9vj | failed, tuple bug | first run |
| 51996595128 | jinja2 GHSA-462w | rejected 3 tries | after da4c0ce |
| 51996618637 | requests GHSA-9wx4 | 1 try, loop bug | after da4c0ce |
| 51996644013 | werkzeug GHSA-f9vj | rejected, loop bug | after da4c0ce |
| 52000257512 | jinja2 GHSA-462w | rejected 3 tries | after a8824dd |
| 52000281983 | requests GHSA-9wx4 | no trusted check | after a8824dd |
| 52000303024 | werkzeug GHSA-f9vj | not accepted, wrong hole | after a8824dd |

True result: 0 of 3 accepted. Files from earlier runs were mixed into
the same folders before run folders existed; that is recorded here,
not hidden.

Batch 2, each once: 52012486672 cryptography r6ph rejected,
52013177810 cryptography 6vqw rejected, 52013980650 pillow 22hg
rejected, 52014754807 pillow 24rc accepted try 2,
52015594755 tornado 5cjw accepted try 2,
52016432828 tornado pcg2 accepted try 1. Batch 2: 3 of 6.

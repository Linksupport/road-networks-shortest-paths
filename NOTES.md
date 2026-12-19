# Road Networks optimization notes

## Round 1 - spec and candidates
- Read BRIEF.md only; examples/ is untouched until verify.py runs.
- Output per map: reachable count and sum of shortest distances from nearest hub (hubs = 0).
- Constraints: N<=5000, M<=25000, S<=10, T<=32, w in [0,1e6], directed, self/parallel/zero edges allowed.
- Candidate A (baseline): parse all ints with list(map(int, bytes.split())); adjacency list of (v,w) tuples; multi-source heapq Dijkstra with sentinel and stale-entry skip.
- Candidate B: pack adjacency entries as ints (w<<13)|v and heap entries as ints (dist<<13)|v; avoids tuple allocation/unpacking, still exact because N<8192.
- Candidate C: Dial buckets; rejected for now because edge weights reach 1e6 so bucket range is larger than heap work for these sparse graphs.
- Candidate D: CSR/parallel arrays; slower in Python due to while loops and repeated indexing, kept only as fallback.
- Plan: write baseline main.py, then verify.py (example byte-compare, 500+ random maps vs Bellman-Ford, 80k-road stress timing, practice timing best of 5). Measure baseline, then run at least two optimisation passes, re-verifying after each.

## Round 2 - planned verifier and first optimisation
- verify.py design: locate repo root (parent of this dir), find example input/reference pairs under examples/; copy main.py into a temp dir with '/input' and '/output' string-replaced by temp paths (no test hooks in main.py); byte-compare outputs.
- Random cross-check: >=500 small random maps covering M=0, S=N, zero weights, self loops, parallel edges, unreachable nodes; reference is naive Bellman-Ford.
- Stress: generate ~80k total roads across several maps with one max-size map; time best of 5 subprocess runs including startup. Also time examples' practice file if detectable.
- Optimization pass 1 (to benchmark against baseline): integer-packed adjacency and heap entries, (w<<13)|v since N<=5000<8192, heap entries (d<<13)|u. Exact, avoids tuple allocation. Alternatively compare with tuples first to measure.
- Optimization pass 2 candidates: flat data iteration without slicing; avoid creating hubs slice; output via single write; local bindings; possibly heapreplace/merge tricks only if exact.

## Round 3 - pass 1 results and pass 2
- Fixed verify.py example discovery: examples/input/*.in paired with examples/reference/*.out (manifest confirms cases ex1-brief, ex2-edges, p1-practice, 750ms cap).
- Pass 1 (packed (w<<13)|v adjacency, packed (d<<13)|u heap, inline reachable sum, 1<<60 INF): all checks passed.
  - ex1-brief OK 0.064s, ex2-edges OK 0.064s, p1-practice OK 0.118s.
  - 600 random maps vs Bellman-Ford OK (0.064s total process), targeted edge maps OK.
  - stress 80,000 roads / 4 maps: OK, best 0.1643s (5 runs all ~0.164s).
  - best-of-5 practice: 0.1141s.
- Pass 2 plan: remove glob import (import cost) and use os.listdir('/input'); drop dead no-op hub loop; local-bind heapq push/pop and mask; keep dedupe via dist check for duplicate hubs; further loop micro-tightening.

## Round 4 - pass 2 and pass 3 results
- Pass 2 (os.listdir instead of glob, heap initial append of packed hubs, heapify, no dead loops): verify.py ALL CHECKS PASSED, repeat runs stable: stress best 0.1643s, p1-practice best 0.1142s, ex1 0.0319s, ex2 0.0640s.
- Pass 3 (hubs slice, zip(it,it,it) edge parse): verify.py ALL CHECKS PASSED; stress best 0.1644s, p1-practice best 0.1141s, ex1 0.0319s, ex2 0.0319s. Kept as final (equal or slightly faster, simpler parsing).
- Breakdown on p1-practice: bytes 557318, 133325 ints; parse ~0.0247s, solve ~0.0273s; remaining ~0.06s is interpreter/heapq startup, so further algorithmic gains are marginal near the 0.75s cap.

## Final constraint-by-constraint verification pass
- Python 3.13 stdlib only, no network: imports are heapq and os; no third-party code. PASS.
- Input discovery: reads the only /input/*.in via os.listdir and endswith('.in'); /output/<same-id>.out written. PASS.
- Output format: one line per map `<reachable count> <sum>`; hubs distance 0 and counted reachable; unreachable excluded. Verified against examples and 600 random Bellman-Ford maps + targeted edge maps (M=0, S=N, zero weights, self loops, parallel edges, unreachable nodes). PASS.
- Constraints N<=5000, S<=10: packed adjacency uses (w<<13)|v and heap (d<<13)|u with MASK 8191 (N<8192); max distance <= 4999*1e6*? path max (N-1)*1e6 ~5e9, shifted ~4e13 well inside Python int. INF=1<<60 safe. PASS.
- Exactness: integer arithmetic only, Dijkstra skip stale `d != dist[u]`, duplicate hubs deduped via `if dist[h]`. PASS.
- Performance: verify.py stress 80,000 roads / 4 maps incl. one max-size map best 0.1644s; p1-practice best 0.1141s; ex1/ex2 best ~0.032s; all far under 0.75s cap. PASS.
- Deliverables: main.py, verify.py, NOTES.md present; main.py contains no test hooks. PASS.

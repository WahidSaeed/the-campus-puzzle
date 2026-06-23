# The Campus Puzzle — Master Scheduling System

In this project, we are trying to build a scheduler that schedules classes according to the flexibility of the professors and their time availability. To avoid an NP-hard infinite runtime by using a typical brute-force algorithm, the system implements a custom pipeline to clean, sort, and use a heuristic greedy, Welsh-Powell graph colouring, Bitmask Dynamic Programming, and backtracking to find the best combination of possibilities to fit the maximum number of students in a classroom without overlapping.

## Quick Start

```bash
cd src
python main.py                       
```

No third-party dependencies are required — everything is standard-library
Python 3.

## Repository Structure

```
/data
  constraints.json       # contraints manually configured as per shared excel
/src
  models.py              # shared data structures + JSON loader
  greedy_solver.py         # Stage 1 — greedy baseline
  graph_engine.py            # Stage 2 — conflict graph + Welsh-Powell coloring
  optimizer.py                # Stage 3 — DP room allocation
  backtracker.py                # Stage 4 — backtracking + best-effort recovery
  main.py                        # runs all stages, prints the Conflict Report
/tests
  test_constraints.py    # validates hard constraints across every stage
/scripts
  generate_data.py        # builds constraints.json from source_data.json
```

## The Dataset

`data/constraints.json` consist of room list, class list, and
3-hour time-slot grid supplied for this assignment:

- **23 classes** across **6 student-group cohorts** (CS-Y1/Y2/Y3,
  BA-Y1/Y2/Y3), with realistic cross-programme sharing built in (e.g.
  *Business Mathematics* is attended by both CS-Y1 and BA-Y1).
- **20 rooms** across two campuses (Berlin: D003–D305, capacities 22–77;
  Potsdam: P003–P_MacPool, capacities 23–60).
- **15 weekly time slots**, each a **3-hour block** (09:00–12:00,
  12:00–15:00, 15:00–18:00, Monday–Friday).
- **78 professors on the roster** (49 freelance, 29 internal), of whom
  **13 actually teach** one of the 23 classes in this instance — the
  remainder represent the realistic situation of a department roster being
  larger than any one semester's active teaching load.
- **3 classes deliberately oversized** (80–87 students) relative to the
  largest room (77 seats), so Stage 4's best-effort recovery and
  manual-intervention reporting are genuinely exercised, not just
  implemented.

### Professor availability

The lists every professor's name and ID but not their
weekly availability, so this was modelled synthetically, reflecting the
real difference between freelance and internal staff:

- **Freelance professors**: available for only **2–3 of the 15** weekly
  slots (reflecting a small, fixed teaching commitment around an outside
  job).
- **Internal professors**: available for **most of the week** (typically
  13–14 of 15 slots), with 1–2 slots blocked for meetings/research time.

This is enforced as a **hard constraint in all four stages**: a class can
never be placed in a slot if professor has not declared as available. In
this instance it turns out to be the *tightest* constraint of all for
several classes.

## Algorithm Justification

| Stage | Algorithm | Complexity | Why it scales |
|---|---|---|---|
| 1 | Greedy first-fit (sort by enrolment, descending) | O(C · T · R) | We used a greedy heuristic because its linear-in-each-dimension complexity (C classes, T time slots, R rooms) allows us to scale to thousands of classes with no combinatorial blow-up — at the cost of being a *local*, non-reconsidering decision rule that can strand later classes. |
| 2 | Conflict graph + Welsh–Powell coloring | O(C²) graph build (O(C) with grouping, as implemented) + O(V + E) coloring | We used Welsh–Powell because, although optimal graph colouring is NP-hard, this greedy degree-ordered heuristic runs in low-polynomial time and in practice uses close to the minimum number of colours, allowing us to scale to large conflict graphs without solving an NP-hard problem exactly. |
| 3 | Bitmask Dynamic Programming (per time slot) | O(2^R · R) per slot, R = rooms in that slot | We used bitmask DP because it reuses optimal sub-solutions for every room subset instead of recomputing them, turning a factorial brute-force assignment problem (O(R!)) into an exponential-but-far-smaller O(2^R · R), which is fully tractable for the realistic room counts (a few dozen per campus) found in university timetabling. |
| 4 | Recursive backtracking, most-constrained-first, with an attempt cap and incumbent tracking | Worst case exponential, bounded in practice by aggressive pruning and a hard attempt cap | We used backtracking because it is the only one of the four approaches that can *recover* from a dead end by undoing a previous decision, which is essential when Stages 1–3's structural blind spots (see below) leave classes unplaced; the attempt cap and incumbent-tracking keep runtime bounded even on instances where no complete solution exists. |

### Stage 1 → Stage 2/3 → Stage 4: what changed and why

**Greedy vs. Graph Colouring.** The greedy baseline scheduled **20/23**
classes (3 unschedulable due to room size) with **100** wasted seats. Graph
colouring guarantees zero *conflict* violations by construction, but
because it fixes time slots from the conflict graph alone — with no notion
of room capacity *or* professor availability — it can (and did) leave
classes unplaceable that the other stages could handle. On this instance
Welsh–Powell only needed **6 colours** (time slots) for 23 classes, which
is excellent for *conflict-freeness*, but combined with Stage 3's room
optimisation only **17/23** classes ended up successfully roomed (72 wasted
seats — lower than greedy's, but at the cost of more classes left out).
This is the central trade-off the report should discuss: graph colouring
optimises for the *fewest time slots*, not the *highest schedule
completeness* — those are different objectives, and adding professor
availability as a third hard constraint makes that gap more visible than
room capacity alone would.

**DP vs. Backtracking.** Stage 3's DP is provably optimal for its
sub-problem (minimum waste *given* a fixed time-slot assignment), but it
cannot move a class to a less-contested slot, nor reconsider a professor's
availability against a different slot — both degrees of freedom belong to
Stage 4. Backtracking, searching jointly over time slot *and* room while
respecting availability throughout, recovered the full **20/23** achievable
classes (the only 3 failures being the structurally oversized classes that
no stage could ever place, since they exceed every room's capacity
regardless of time slot or professor) in well under its attempt cap.

### Pruning Strategy (Stage 4)

1. **Most-constrained-first ordering** — classes are tried largest-enrolment
   first, so a class that *cannot* be placed anywhere fails fast, near the
   root of the search tree, instead of after dozens of smaller classes have
   already been committed around it.
2. **Hard capacity pre-filtering** — rooms smaller than the class are never
   generated as a candidate in the first place, rather than generated and
   then rejected; this shrinks the branching factor directly.
3. **Availability pre-filtering** — time slots outside a class's
   professor's declared availability are never generated as a candidate
   either, for the same reason; for freelance professors (2-3 available
   slots out of 15) this is often the single biggest branching-factor
   reduction in the whole search.
4. **Structural infeasibility removed before search starts** — any class
   larger than every available room is filtered out before backtracking
   begins (it can never be placed by definition), so the search only ever
   spends attempts on classes that are *possibly* placeable.
5. **Attempt cap + incumbent tracking ("best effort")** — the search keeps
   the best complete-or-partial assignment found so far and stops once a
   bounded attempt budget is exhausted, rather than exhaustively proving
   infeasibility (which can be exponential).

## The Conflict Report

```
Scheduled C001   Programming in Python         Mon-12:00-15:00 P_Auditorium   Wasted 2 seats
Scheduled C003   Digital Logic and Computer Architecture Mon-15:00-18:00 D005 Wasted 1 seats
Scheduled C006   Database Management Systems   Fri-12:00-15:00 P009           Perfect Fit
Scheduled C011   Software Engineering and Development Mon-12:00-15:00 D304   Perfect Fit
Scheduled C014   Managerial Economics          Mon-09:00-12:00 D003           Perfect Fit
...
Unscheduled C002   Business Mathematics                        N/A            N/A
Unscheduled C008   Statistics for Data Science                 N/A            N/A
Unscheduled C022   Ethics and Governance in a Digital Society  N/A            N/A
```

Full output is reproduced by running `python src/main.py`.

## The Manual Fix Log

Three classes could not be scheduled by any stage, because their enrolment
exceeds the capacity of every room in the dataset (this is a capacity
limitation only — professor availability was not the blocking factor for
any of these three):

- **C002 — Business Mathematics**: 87 students, largest room seats 77.
- **C008 — Statistics for Data Science**: 85 students, largest room seats 77.
- **C022 — Ethics and Governance in a Digital Society**: 80 students, largest room seats 77.

**Recommended human action**, in priority order:

1. **Split into two sections.** Each of these classes is only marginally
   over capacity (3–10 seats short of the largest room). Splitting into two
   smaller sections taught back-to-back (or by a second professor) is the
   lowest-disruption fix and keeps both sections inside the existing room
   stock.
2. **Book an external or overflow venue** for the specific time slot the
   schedule already assigned, preserving the rest of the schedule unchanged.
3. **Escalate to Facilities** if neither option is viable, to either confirm
   a larger room exists outside this dataset's scope or approve a capacity
   exception.

The manager only needs to resolve **3 of 23** classes (13%) by hand — the
"minimum-conflict state" the brief asks the algorithm to converge to.

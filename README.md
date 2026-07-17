# python-learn

## Problem 1: Optimising Delivery Routes

`delivery_route_optimizer.py` designs an algorithm to find an efficient route
for a delivery driver who starts at a depot, visits every customer address once,
and returns to the depot. This is the classic **Travelling Salesperson Problem
(TSP)**.

### How to run

```bash
python3 delivery_route_optimizer.py
```

You will get a menu:

1. **Run with sample delivery map** – solves a built-in 6-stop example.
2. **Enter my own delivery map** – type in your own depot and customer
   coordinates.
3. **Exit**.

### Approach

The map is modelled as a **weighted graph**:

- **Nodes** are `Location` objects (the depot and each customer).
- **Edges** are the straight-line (Euclidean) distances between locations,
  cached in a dictionary so each distance is only computed once.

Three strategies are then applied and compared:

| Strategy | Type | What it does | Time complexity |
| --- | --- | --- | --- |
| **Nearest Neighbour** | Greedy heuristic | From the current stop, always drive to the closest unvisited stop. Fast, but can miss the best route. | `O(n^2)` |
| **2-opt** | Approximation / local search | Repeatedly reverse route segments to untangle crossing paths and shorten the trip. | `O(n^2)` per pass |
| **Brute Force** | Exact | Tries every possible ordering and keeps the shortest. Only practical for a few stops. | `O(n!)` |

Brute force is automatically skipped when there are too many stops, because
`n!` grows far too quickly (e.g. 10 stops already means over 360,000 orderings).
For small maps it is used to confirm that the heuristics are producing
near-optimal routes.

### Evaluating time complexity against the number of nodes

- Greedy Nearest Neighbour scales well: doubling the number of stops roughly
  quadruples the work (`O(n^2)`).
- 2-opt is also polynomial (`O(n^2)` per improvement pass) and usually turns a
  greedy route into a near-optimal one.
- Brute force is factorial (`O(n!)`) and becomes unusable beyond ~10 stops,
  which is exactly why heuristics and approximation methods are needed for real
  delivery routing.

### Programming concepts used (per the brief)

- **OOP** – `Location`, `Graph`, `Route`, and `RouteOptimizer` classes with
  encapsulated data and methods.
- **Variables** – running totals, counters, and best-so-far trackers.
- **Tuples** – immutable `(x, y)` coordinates and sorted edge keys.
- **Lists** – ordered sequences of stops that form a route.
- **Dictionaries** – the graph's adjacency / distance cache.

# Optimising Delivery Routes

This Python program models a depot, customer addresses, and travel costs as a
weighted graph. It uses the **Nearest Neighbour** TSP heuristic to visit every
customer and return to the depot, then optionally applies **2-opt** to improve
the route.

## Run

```bash
python3 delivery_routes.py
python3 -m unittest -v
```

Example output:

```text
Greedy route: Depot -> David -> Alice -> Carol -> Bob -> Depot
Greedy cost: 27.0
Improved route: Depot -> David -> Alice -> Carol -> Bob -> Depot
Improved cost: 27.0
```

## Python concepts used

- **OOP:** `DeliveryGraph`, `Route`, and `RouteOptimizer` classes separate the
  graph data, route result, and algorithms.
- **Dictionary:** the graph is an adjacency dictionary:
  `{location: {neighbour: travel_cost}}`.
- **List:** paths, possible next stops, and the route under construction.
- **Tuple:** each edge is represented by `(location, cost)`, and the completed
  route is stored as an immutable tuple.
- **Set:** tracks unvisited locations with fast membership and removal.
- **Variables:** hold the current location, total cost, candidates, and route.

## Algorithm

Starting at the depot, Nearest Neighbour selects the cheapest direct path to an
unvisited customer. After all customers are visited, it adds the path back to
the depot. This is a heuristic: it is fast, but it does not always find the
globally shortest TSP route. The 2-opt approximation step tests reversed route
segments and keeps improvements.

For `V` locations:

- Graph storage uses `O(V²)` space for a complete graph.
- Nearest Neighbour uses `O(V²)` time and `O(V)` extra space.
- This straightforward 2-opt implementation uses up to `O(V³)` time per
  improvement pass because each candidate route is recalculated.
- An exact brute-force TSP solution would take `O(V!)` time, so these heuristics
  are more practical as the number of customers grows.

The input graph should contain direct paths between every pair of locations
used by the route. Costs may represent distance, travel time, or another
positive delivery cost.

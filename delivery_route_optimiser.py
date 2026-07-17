"""
Problem 1: Optimising Delivery Routes
=====================================

A delivery driver must visit multiple customer addresses and return to the
starting point (the depot). This is the classic Travelling Salesperson
Problem (TSP), which is NP-hard, so for realistic input sizes we use
heuristics / approximation methods instead of brute force:

1. Nearest Neighbour (greedy construction)  ->  O(n^2)
2. 2-opt improvement (local search)         ->  O(n^2) per pass
3. Brute force (exact, tiny inputs only)    ->  O(n!)  used here just to
   verify the heuristics on small examples.

Language features demonstrated (as required):
    * OOP            -> Location, DeliveryGraph, RouteOptimiser, Route classes
    * Variables      -> throughout
    * Tuples         -> (x, y) coordinates, (a, b) edge keys, returned pairs
    * Lists          -> ordered route of stops, list of locations
    * Dictionaries   -> distance matrix / adjacency map of the graph
    * Data structures-> graph (dict of dicts), set of unvisited nodes
"""

from itertools import permutations
import math


class Location:
    """A single customer address (a node in the graph).

    The coordinates are stored as a tuple (x, y) — e.g. kilometres on a
    city map or projected GPS coordinates.
    """

    def __init__(self, name, coordinates):
        self.name = name                    # variable: str
        self.coordinates = coordinates      # tuple: (x, y)

    def distance_to(self, other):
        """Straight-line (Euclidean) distance to another location."""
        x1, y1 = self.coordinates           # tuple unpacking
        x2, y2 = other.coordinates
        return math.hypot(x2 - x1, y2 - y1)

    def __repr__(self):
        return f"Location({self.name!r}, {self.coordinates})"


class Route:
    """An ordered tour: depot -> every customer exactly once -> depot."""

    def __init__(self, stops, total_distance):
        self.stops = stops                  # list of Location objects
        self.total_distance = total_distance

    def __str__(self):
        path = " -> ".join(stop.name for stop in self.stops)
        return f"{path}   (total: {self.total_distance:.2f} km)"


class DeliveryGraph:
    """Complete weighted graph of all delivery locations.

    The graph is stored as a dictionary of dictionaries (adjacency map):

        distances = {
            "Depot":   {"Alice": 5.0, "Bob": 7.2, ...},
            "Alice":   {"Depot": 5.0, "Bob": 3.1, ...},
            ...
        }

    Looking up the distance between any two locations is O(1).
    Building the matrix for n locations costs O(n^2) time and space.
    """

    def __init__(self):
        self.locations = {}                 # dict: name -> Location
        self.distances = {}                 # dict of dicts: adjacency map

    def add_location(self, name, coordinates):
        """Add a node and connect it to every existing node (edges)."""
        new_location = Location(name, coordinates)
        self.distances[name] = {}

        for existing_name, existing_location in self.locations.items():
            weight = new_location.distance_to(existing_location)
            # Undirected graph: store the edge in both directions.
            self.distances[name][existing_name] = weight
            self.distances[existing_name][name] = weight

        self.locations[name] = new_location
        return new_location

    def distance(self, name_a, name_b):
        """Edge weight between two nodes, O(1) dictionary lookup."""
        if name_a == name_b:
            return 0.0
        return self.distances[name_a][name_b]

    def route_length(self, names):
        """Total length of a closed tour given as a list of node names."""
        total = 0.0
        for i in range(len(names)):
            # Wrap around with modulo so the tour returns to the start.
            total += self.distance(names[i], names[(i + 1) % len(names)])
        return total

    def location_names(self):
        return list(self.locations.keys())


class RouteOptimiser:
    """Solves the TSP over a DeliveryGraph using heuristics."""

    def __init__(self, graph, depot_name):
        self.graph = graph
        self.depot_name = depot_name

    # ------------------------------------------------------------------
    # 1. Nearest Neighbour — greedy construction heuristic, O(n^2)
    # ------------------------------------------------------------------
    def nearest_neighbour(self):
        """Always drive to the closest customer not visited yet.

        For each of the n stops we scan the remaining unvisited nodes to
        find the nearest one, giving O(n^2) overall. Fast, but the result
        is typically ~10-25% longer than the true optimum.
        """
        unvisited = set(self.graph.location_names())    # set: O(1) removal
        unvisited.remove(self.depot_name)

        tour = [self.depot_name]                        # list: ordered stops
        current = self.depot_name

        while unvisited:
            # Greedy choice: nearest unvisited customer.
            nearest = min(unvisited, key=lambda name: self.graph.distance(current, name))
            tour.append(nearest)
            unvisited.remove(nearest)
            current = nearest

        return self._build_route(tour)

    # ------------------------------------------------------------------
    # 2. 2-opt — local search improvement, O(n^2) per improvement pass
    # ------------------------------------------------------------------
    def two_opt(self, tour_names):
        """Repeatedly uncross pairs of edges while it shortens the tour.

        A 2-opt move replaces edges (a,b) and (c,d) with (a,c) and (b,d)
        by reversing the segment between them. Each full pass checks
        O(n^2) pairs; passes repeat until no improvement is found.
        """
        tour = list(tour_names)             # copy so the input list is untouched
        improved = True

        while improved:
            improved = False
            for i in range(1, len(tour) - 1):
                for j in range(i + 1, len(tour)):
                    a, b = tour[i - 1], tour[i]          # tuple-style unpacking
                    c, d = tour[j], tour[(j + 1) % len(tour)]
                    if a == c or b == d:
                        continue
                    # Change in length if we swap the two edges.
                    delta = (self.graph.distance(a, c) + self.graph.distance(b, d)) - (
                        self.graph.distance(a, b) + self.graph.distance(c, d)
                    )
                    if delta < -1e-10:
                        tour[i : j + 1] = reversed(tour[i : j + 1])
                        improved = True

        return self._build_route(tour)

    def optimise(self):
        """Full pipeline: greedy construction + local-search improvement."""
        greedy_route = self.nearest_neighbour()
        stop_names = [stop.name for stop in greedy_route.stops[:-1]]
        improved_route = self.two_opt(stop_names)
        return greedy_route, improved_route              # returned as a tuple

    # ------------------------------------------------------------------
    # 3. Brute force — exact but O(n!), only for verifying small cases
    # ------------------------------------------------------------------
    def brute_force(self):
        """Try every possible ordering of customers. Only feasible for
        roughly n <= 10, since the number of tours grows as (n-1)!.
        """
        customers = [n for n in self.graph.location_names() if n != self.depot_name]
        best_tour, best_length = None, math.inf

        for perm in permutations(customers):
            candidate = [self.depot_name] + list(perm)
            length = self.graph.route_length(candidate)
            if length < best_length:
                best_tour, best_length = candidate, length

        return self._build_route(best_tour)

    def _build_route(self, tour_names):
        """Turn a list of names into a Route object (closing the loop)."""
        stops = [self.graph.locations[name] for name in tour_names]
        stops.append(self.graph.locations[tour_names[0]])   # return to depot
        return Route(stops, self.graph.route_length(tour_names))


def main():
    # Customer addresses as a dictionary: name -> (x, y) coordinate tuple.
    addresses = {
        "Depot":    (0.0, 0.0),
        "Alice":    (2.0, 4.0),
        "Bob":      (5.0, 1.0),
        "Charlie":  (6.0, 6.0),
        "Diana":    (1.0, 7.0),
        "Ethan":    (8.0, 3.0),
        "Fatima":   (4.0, 8.0),
        "George":   (7.0, 9.0),
        "Hana":     (3.0, 2.0),
    }

    # Build the graph (nodes + weighted edges).
    graph = DeliveryGraph()
    for name, coords in addresses.items():
        graph.add_location(name, coords)

    optimiser = RouteOptimiser(graph, depot_name="Depot")

    greedy_route, improved_route = optimiser.optimise()
    exact_route = optimiser.brute_force()   # feasible here: only 8 customers

    print("Delivery Route Optimisation (TSP)")
    print("=" * 60)
    print(f"Nearest Neighbour  : {greedy_route}")
    print(f"NN + 2-opt         : {improved_route}")
    print(f"Brute force (exact): {exact_route}")
    print()
    gap = (improved_route.total_distance / exact_route.total_distance - 1) * 100
    print(f"Heuristic is within {gap:.2f}% of the optimal tour length.")
    print()
    print("Time complexity vs number of nodes n:")
    print("  * Build distance matrix : O(n^2)")
    print("  * Nearest Neighbour     : O(n^2)")
    print("  * 2-opt improvement     : O(n^2) per pass")
    print("  * Brute force (exact)   : O(n!)  — intractable beyond ~10 stops")


if __name__ == "__main__":
    main()

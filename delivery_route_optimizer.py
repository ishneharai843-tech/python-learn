"""
Optimising Delivery Routes (Travelling Salesperson Problem)
-----------------------------------------------------------
This program finds an efficient route for a delivery driver who must start at a
depot, visit every customer address exactly once, and return to the depot.

The problem is a classic Travelling Salesperson Problem (TSP). Finding the
guaranteed shortest route is very expensive (factorial time), so this program
demonstrates three practical strategies:

1. Brute Force (exact)      - tries every possible ordering. Only usable for a
                              small number of stops. Time complexity: O(n!).
2. Nearest Neighbour        - a greedy heuristic: always drive to the closest
   (heuristic)                unvisited stop. Fast but not always optimal.
                              Time complexity: O(n^2).
3. 2-opt improvement        - an approximation method that repeatedly untangles
   (local search)             crossing paths to shorten a route.
                              Time complexity: O(n^2) per pass.

Programming concepts demonstrated (as required by the brief):
- OOP:          Location, Graph, Route and RouteOptimizer classes.
- Variables:    counters, running totals, best-so-far trackers.
- Tuples:       immutable (x, y) coordinates and ordered edge keys.
- Lists:        ordered sequences of stops that make up a route.
- Dictionaries: adjacency structure of the graph and a distance cache.
"""

import itertools
import math


class Location:
    """
    Represents a single place the driver can visit (the depot or a customer).

    Attributes:
    - name        : a human-readable label, e.g. "Depot" or "Customer A".
    - coordinates : an immutable tuple (x, y) describing the map position.
    """

    def __init__(self, name, x, y):
        self._name = name
        # A tuple is used because a coordinate pair should never change.
        self._coordinates = (x, y)

    def get_name(self):
        return self._name

    def get_coordinates(self):
        return self._coordinates

    def distance_to(self, other):
        """
        Straight-line (Euclidean) distance between this location and another.
        Returns a float.
        """
        x1, y1 = self._coordinates
        x2, y2 = other.get_coordinates()
        return math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)

    def __str__(self):
        x, y = self._coordinates
        return f"{self._name} ({x}, {y})"


class Graph:
    """
    Models the delivery map as a weighted graph.

    - Nodes  : Location objects, stored in a list.
    - Edges  : distances between every pair of locations.

    The distances are stored in a dictionary (an adjacency map) so any edge can
    be looked up quickly. The key is a tuple (name_a, name_b) and the value is
    the distance between them. This caching means each distance is only
    calculated once.
    """

    def __init__(self):
        self._locations = []          # list of Location objects
        self._distances = {}          # dict: (name_a, name_b) -> distance

    def add_location(self, location):
        """Add a Location node to the graph."""
        self._locations.append(location)

    def get_locations(self):
        return self._locations

    def _edge_key(self, name_a, name_b):
        """
        Build a consistent dictionary key for the edge between two nodes.
        Sorting the names means (A, B) and (B, A) map to the same key, because
        the road distance is the same in both directions (an undirected graph).
        """
        return tuple(sorted((name_a, name_b)))

    def build_distance_matrix(self):
        """
        Pre-compute the distance between every pair of locations and store the
        results in the adjacency dictionary.

        Time complexity: O(n^2) because every node is compared with every other
        node.
        """
        for location_a in self._locations:
            for location_b in self._locations:
                if location_a is location_b:
                    continue
                key = self._edge_key(location_a.get_name(), location_b.get_name())
                if key not in self._distances:
                    self._distances[key] = location_a.distance_to(location_b)

    def distance_between(self, location_a, location_b):
        """
        Return the cached distance between two locations.
        Falls back to calculating it directly if it is missing.
        """
        key = self._edge_key(location_a.get_name(), location_b.get_name())
        if key not in self._distances:
            self._distances[key] = location_a.distance_to(location_b)
        return self._distances[key]

    def display(self):
        """Print all locations and the distance table of the graph."""
        print("\nDelivery map locations:")
        for location in self._locations:
            print(f"  - {location}")

        print("\nDistances between locations:")
        for (name_a, name_b), distance in sorted(self._distances.items()):
            print(f"  {name_a} <-> {name_b}: {distance:.2f}")


class Route:
    """
    Represents one complete round trip.

    - stops          : an ordered list of Location objects. It starts and ends
                       at the depot, e.g. [Depot, A, C, B, Depot].
    - total_distance : the summed length of the whole trip (a float).
    """

    def __init__(self, stops, total_distance):
        self._stops = stops
        self._total_distance = total_distance

    def get_stops(self):
        return self._stops

    def get_total_distance(self):
        return self._total_distance

    def __str__(self):
        path = " -> ".join(stop.get_name() for stop in self._stops)
        return f"{path}\n  Total distance: {self._total_distance:.2f}"


class RouteOptimizer:
    """
    Contains the algorithms that turn a Graph into an efficient Route.

    The depot is always the first location added to the graph. Every route
    begins and ends at the depot.
    """

    def __init__(self, graph):
        self._graph = graph

    def _route_length(self, ordered_stops):
        """
        Add up the distance of a full ordered trip.
        `ordered_stops` is a list of Location objects, depot first and last.
        """
        total = 0.0
        for index in range(len(ordered_stops) - 1):
            total += self._graph.distance_between(
                ordered_stops[index], ordered_stops[index + 1]
            )
        return total

    def nearest_neighbour(self):
        """
        Greedy Nearest Neighbour heuristic.

        Strategy: starting at the depot, repeatedly drive to the closest stop
        that has not been visited yet, then return to the depot at the end.

        Time complexity: O(n^2) - for each of the n stops we scan the remaining
        unvisited stops to find the nearest one.
        """
        locations = self._graph.get_locations()
        if not locations:
            return Route([], 0.0)

        depot = locations[0]
        unvisited = locations[1:]          # list of stops still to visit
        route_stops = [depot]              # list building the ordered path
        current = depot

        while unvisited:
            nearest_stop = None
            nearest_distance = math.inf    # variable tracking the best so far
            for candidate in unvisited:
                distance = self._graph.distance_between(current, candidate)
                if distance < nearest_distance:
                    nearest_distance = distance
                    nearest_stop = candidate

            route_stops.append(nearest_stop)
            unvisited.remove(nearest_stop)
            current = nearest_stop

        route_stops.append(depot)          # return home
        return Route(route_stops, self._route_length(route_stops))

    def two_opt(self, route):
        """
        2-opt local search improvement (an approximation method).

        Strategy: repeatedly look for two edges that cross or detour, and
        reverse the segment between them if doing so shortens the route. This
        keeps running until no improving swap can be found.

        Time complexity: O(n^2) per improvement pass.
        """
        best_stops = route.get_stops()[:]        # copy of the list
        best_distance = route.get_total_distance()
        improved = True

        while improved:
            improved = False
            # The first and last stops (the depot) are fixed in place.
            for i in range(1, len(best_stops) - 2):
                for j in range(i + 1, len(best_stops) - 1):
                    new_stops = best_stops[:]
                    # Reverse the segment between i and j (inclusive).
                    new_stops[i:j + 1] = reversed(new_stops[i:j + 1])
                    new_distance = self._route_length(new_stops)
                    if new_distance < best_distance:
                        best_stops = new_stops
                        best_distance = new_distance
                        improved = True

        return Route(best_stops, best_distance)

    def brute_force(self):
        """
        Exact brute-force search (tries every ordering of the customer stops).

        Strategy: generate every permutation of the non-depot stops, wrap each
        with the depot at the start and end, and keep the shortest.

        Time complexity: O(n!) - only practical for a handful of stops. It is
        included so the heuristic results can be compared against the true best.
        """
        locations = self._graph.get_locations()
        if len(locations) <= 1:
            return Route(locations[:], 0.0)

        depot = locations[0]
        customers = locations[1:]

        best_route = None
        best_distance = math.inf

        for permutation in itertools.permutations(customers):
            ordered_stops = [depot] + list(permutation) + [depot]
            distance = self._route_length(ordered_stops)
            if distance < best_distance:
                best_distance = distance
                best_route = ordered_stops

        return Route(best_route, best_distance)


def build_sample_graph():
    """
    Create a small example map so the program can be demonstrated instantly.
    The first location is always treated as the depot.

    Returns a fully built Graph object.
    """
    # Each entry is a tuple: (name, x, y).
    sample_locations = [
        ("Depot", 0, 0),
        ("Customer A", 2, 3),
        ("Customer B", 5, 4),
        ("Customer C", 1, 7),
        ("Customer D", 6, 1),
        ("Customer E", 3, 5),
    ]

    graph = Graph()
    for name, x, y in sample_locations:
        graph.add_location(Location(name, x, y))

    graph.build_distance_matrix()
    return graph


def read_float(prompt):
    """Ask for a number and keep asking until a valid one is entered."""
    while True:
        text = input(prompt).strip()
        try:
            return float(text)
        except ValueError:
            print("Invalid number. Please try again.")


def build_graph_from_user():
    """
    Let the user type in their own depot and customer coordinates.
    Returns a built Graph, or None if there are not enough locations.
    """
    graph = Graph()

    print("\nFirst, enter the depot (starting point).")
    depot_x = read_float("  Depot X coordinate: ")
    depot_y = read_float("  Depot Y coordinate: ")
    graph.add_location(Location("Depot", depot_x, depot_y))

    count = 0
    while True:
        choice = input("\nAdd a customer stop? (y/n): ").strip().lower()
        if choice == "n":
            break
        if choice != "y":
            print("Please enter 'y' or 'n'.")
            continue

        count += 1
        name = input("  Customer name (or press Enter for a default): ").strip()
        if name == "":
            name = f"Customer {count}"
        x = read_float("  X coordinate: ")
        y = read_float("  Y coordinate: ")
        graph.add_location(Location(name, x, y))

    if len(graph.get_locations()) < 2:
        print("You need at least one customer stop. Returning to menu.")
        return None

    graph.build_distance_matrix()
    return graph


def solve_and_report(graph):
    """
    Run every algorithm on the graph and print a comparison of the results.
    """
    optimizer = RouteOptimizer(graph)
    number_of_stops = len(graph.get_locations())

    graph.display()

    print("\n--- Nearest Neighbour (greedy heuristic, O(n^2)) ---")
    nn_route = optimizer.nearest_neighbour()
    print(nn_route)

    print("\n--- 2-opt Improvement (approximation, O(n^2) per pass) ---")
    improved_route = optimizer.two_opt(nn_route)
    print(improved_route)

    # Brute force is only safe for a small number of stops (n! grows fast).
    if number_of_stops <= 9:
        print("\n--- Brute Force (exact, O(n!)) ---")
        exact_route = optimizer.brute_force()
        print(exact_route)
    else:
        print("\n--- Brute Force (exact, O(n!)) ---")
        print("  Skipped: too many stops for brute force to finish quickly.")


def main():
    """
    Main menu loop for the Delivery Route Optimiser.
    """
    while True:
        print("\n=== Delivery Route Optimiser (TSP) ===")
        print("1. Run with sample delivery map")
        print("2. Enter my own delivery map")
        print("3. Exit")

        choice = input("Choose an option (1-3): ").strip()

        if choice == "1":
            graph = build_sample_graph()
            solve_and_report(graph)

        elif choice == "2":
            graph = build_graph_from_user()
            if graph is not None:
                solve_and_report(graph)

        elif choice == "3":
            print("Exiting program. Goodbye!")
            break

        else:
            print("Invalid choice. Please enter 1, 2, or 3.")


if __name__ == "__main__":
    main()

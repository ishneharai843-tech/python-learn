"""Greedy delivery-route optimisation using a weighted graph."""

from dataclasses import dataclass
from math import inf
from typing import Dict, List, Set, Tuple


Location = str
Edge = Tuple[Location, float]


class DeliveryGraph:
    """An undirected weighted graph of locations and travel costs."""

    def __init__(self) -> None:
        self._paths: Dict[Location, Dict[Location, float]] = {}

    def add_location(self, location: Location) -> None:
        """Add a location if it is not already in the graph."""
        if not location:
            raise ValueError("A location name cannot be empty")
        self._paths.setdefault(location, {})

    def add_path(
        self, first: Location, second: Location, travel_cost: float
    ) -> None:
        """Add a two-way path between two different locations."""
        if first == second:
            raise ValueError("A path must connect two different locations")
        if travel_cost <= 0:
            raise ValueError("Travel cost must be greater than zero")

        self.add_location(first)
        self.add_location(second)
        self._paths[first][second] = float(travel_cost)
        self._paths[second][first] = float(travel_cost)

    def locations(self) -> List[Location]:
        """Return a list of all location names."""
        return list(self._paths)

    def neighbours(self, location: Location) -> Dict[Location, float]:
        """Return the neighbours and costs for a location."""
        if location not in self._paths:
            raise KeyError(f"Unknown location: {location}")
        return dict(self._paths[location])

    def cost(self, first: Location, second: Location) -> float:
        """Return the cost of a direct path."""
        try:
            return self._paths[first][second]
        except KeyError as error:
            raise ValueError(f"No direct path from {first} to {second}") from error


@dataclass(frozen=True)
class Route:
    """The ordered stops and total cost of a round trip."""

    stops: Tuple[Location, ...]
    total_cost: float


class RouteOptimizer:
    """Find and improve delivery routes in a graph."""

    def __init__(self, graph: DeliveryGraph) -> None:
        self.graph = graph

    def nearest_neighbour(self, start: Location) -> Route:
        """Build a round trip by repeatedly visiting the closest unvisited node."""
        locations: Set[Location] = set(self.graph.locations())
        if start not in locations:
            raise ValueError(f"Starting location is not in the graph: {start}")
        if len(locations) == 1:
            return Route((start, start), 0.0)

        unvisited: Set[Location] = locations - {start}
        route: List[Location] = [start]
        current: Location = start
        total_cost: float = 0.0

        while unvisited:
            candidates: List[Edge] = [
                (location, cost)
                for location, cost in self.graph.neighbours(current).items()
                if location in unvisited
            ]
            if not candidates:
                raise ValueError(
                    f"Cannot reach remaining locations from {current}: "
                    f"{sorted(unvisited)}"
                )

            # The name makes equal-cost choices deterministic.
            next_location, cost = min(candidates, key=lambda edge: (edge[1], edge[0]))
            route.append(next_location)
            unvisited.remove(next_location)
            total_cost += cost
            current = next_location

        total_cost += self.graph.cost(current, start)
        route.append(start)
        return Route(tuple(route), total_cost)

    def improve_with_two_opt(self, route: Route) -> Route:
        """Improve a route by reversing segments until no 2-opt move helps."""
        stops: List[Location] = list(route.stops)
        if len(stops) < 5:
            return route

        improved = True
        while improved:
            improved = False
            best_cost = self._route_cost(stops)
            best_stops = stops

            for first in range(1, len(stops) - 2):
                for second in range(first + 1, len(stops) - 1):
                    candidate = (
                        stops[:first]
                        + list(reversed(stops[first : second + 1]))
                        + stops[second + 1 :]
                    )
                    candidate_cost = self._route_cost(candidate)
                    if candidate_cost < best_cost:
                        best_cost = candidate_cost
                        best_stops = candidate
                        improved = True

            stops = best_stops

        return Route(tuple(stops), self._route_cost(stops))

    def _route_cost(self, stops: List[Location]) -> float:
        total = 0.0
        for first, second in zip(stops, stops[1:]):
            try:
                total += self.graph.cost(first, second)
            except ValueError:
                return inf
        return total


def build_example_graph() -> DeliveryGraph:
    """Create a small complete graph for demonstration."""
    graph = DeliveryGraph()
    paths: List[Tuple[Location, Location, float]] = [
        ("Depot", "Alice", 7),
        ("Depot", "Bob", 9),
        ("Depot", "Carol", 8),
        ("Depot", "David", 6),
        ("Alice", "Bob", 10),
        ("Alice", "Carol", 4),
        ("Alice", "David", 3),
        ("Bob", "Carol", 5),
        ("Bob", "David", 8),
        ("Carol", "David", 6),
    ]
    for first, second, cost in paths:
        graph.add_path(first, second, cost)
    return graph


def main() -> None:
    graph = build_example_graph()
    optimizer = RouteOptimizer(graph)
    greedy_route = optimizer.nearest_neighbour("Depot")
    improved_route = optimizer.improve_with_two_opt(greedy_route)

    print("Greedy route:", " -> ".join(greedy_route.stops))
    print("Greedy cost:", greedy_route.total_cost)
    print("Improved route:", " -> ".join(improved_route.stops))
    print("Improved cost:", improved_route.total_cost)


if __name__ == "__main__":
    main()

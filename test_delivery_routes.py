import unittest

from delivery_routes import DeliveryGraph, Route, RouteOptimizer, build_example_graph


class DeliveryGraphTests(unittest.TestCase):
    def test_path_is_stored_in_both_directions(self) -> None:
        graph = DeliveryGraph()
        graph.add_path("Depot", "Customer", 3)

        self.assertEqual(graph.cost("Depot", "Customer"), 3)
        self.assertEqual(graph.cost("Customer", "Depot"), 3)

    def test_rejects_invalid_path_cost(self) -> None:
        graph = DeliveryGraph()

        with self.assertRaises(ValueError):
            graph.add_path("Depot", "Customer", 0)


class RouteOptimizerTests(unittest.TestCase):
    def test_nearest_neighbour_visits_every_location_and_returns(self) -> None:
        optimizer = RouteOptimizer(build_example_graph())

        route = optimizer.nearest_neighbour("Depot")

        self.assertEqual(
            route.stops, ("Depot", "David", "Alice", "Carol", "Bob", "Depot")
        )
        self.assertEqual(route.total_cost, 27)
        self.assertEqual(len(set(route.stops[:-1])), 5)

    def test_single_location_round_trip_costs_zero(self) -> None:
        graph = DeliveryGraph()
        graph.add_location("Depot")

        route = RouteOptimizer(graph).nearest_neighbour("Depot")

        self.assertEqual(route, Route(("Depot", "Depot"), 0))

    def test_unknown_start_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            RouteOptimizer(build_example_graph()).nearest_neighbour("Missing")

    def test_disconnected_graph_is_rejected(self) -> None:
        graph = DeliveryGraph()
        graph.add_path("Depot", "A", 1)
        graph.add_location("B")

        with self.assertRaises(ValueError):
            RouteOptimizer(graph).nearest_neighbour("Depot")

    def test_two_opt_never_makes_route_worse(self) -> None:
        optimizer = RouteOptimizer(build_example_graph())
        greedy = optimizer.nearest_neighbour("Depot")

        improved = optimizer.improve_with_two_opt(greedy)

        self.assertLessEqual(improved.total_cost, greedy.total_cost)
        self.assertEqual(improved.stops[0], improved.stops[-1])
        self.assertEqual(set(improved.stops), set(greedy.stops))


if __name__ == "__main__":
    unittest.main()

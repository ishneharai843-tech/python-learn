"""
Graphical interface for the Delivery Route Optimiser (Problem 1).

Run with:
    python3 delivery_route_gui.py

Features
--------
* A map (tkinter Canvas) showing the depot and every customer address.
* Click anywhere on the map to add a new customer at that point.
* Buttons to run each algorithm from delivery_route_optimiser.py:
      - Nearest Neighbour (greedy, O(n^2))
      - Nearest Neighbour + 2-opt improvement
      - Brute force (exact, disabled beyond 10 customers because it is O(n!))
* The chosen route is drawn on the map with numbered stops and the
  total distance is shown, alongside a text log comparing the results.

The GUI reuses the same OOP model (Location, DeliveryGraph, RouteOptimiser,
Route) and the same tuples / lists / dictionaries as the console program.
"""

import tkinter as tk
from tkinter import messagebox, ttk

from delivery_route_optimiser import DeliveryGraph, RouteOptimiser

# Map extents in "kilometres" — the same coordinate space as the demo data.
WORLD_SIZE = 10.0          # world coordinates run from 0 to 10 on both axes
CANVAS_SIZE = 560          # canvas is square, in pixels
MARGIN = 40                # pixel margin around the drawable area

# Default customer addresses: dictionary of name -> (x, y) coordinate tuple.
DEFAULT_ADDRESSES = {
    "Depot":   (0.5, 0.5),
    "Alice":   (2.0, 4.0),
    "Bob":     (5.0, 1.0),
    "Charlie": (6.0, 6.0),
    "Diana":   (1.0, 7.0),
    "Ethan":   (8.0, 3.0),
    "Fatima":  (4.0, 8.0),
    "George":  (7.0, 9.0),
    "Hana":    (3.0, 2.0),
}

BRUTE_FORCE_LIMIT = 10     # max customers for the O(n!) exact search


class DeliveryRouteApp:
    """Main window: map canvas on the left, controls and log on the right."""

    def __init__(self, root):
        self.root = root
        self.root.title("Delivery Route Optimiser — TSP heuristics")
        self.root.resizable(False, False)

        self.addresses = dict(DEFAULT_ADDRESSES)   # name -> (x, y) tuple
        self.next_customer_id = 1                  # for auto-named new stops
        self.current_route = None                  # Route currently displayed

        self._build_widgets()
        self._redraw()

    # ------------------------------------------------------------------
    # Widget layout
    # ------------------------------------------------------------------
    def _build_widgets(self):
        main = ttk.Frame(self.root, padding=10)
        main.grid(row=0, column=0)

        # Left: the map canvas.
        self.canvas = tk.Canvas(
            main,
            width=CANVAS_SIZE,
            height=CANVAS_SIZE,
            bg="#f5f7fa",
            highlightthickness=1,
            highlightbackground="#b0b8c4",
        )
        self.canvas.grid(row=0, column=0, rowspan=2, padx=(0, 12))
        self.canvas.bind("<Button-1>", self._on_canvas_click)

        # Right: controls.
        controls = ttk.Frame(main)
        controls.grid(row=0, column=1, sticky="new")

        ttk.Label(controls, text="Algorithms", font=("TkDefaultFont", 11, "bold")).pack(
            anchor="w", pady=(0, 4)
        )
        ttk.Button(
            controls, text="Nearest Neighbour (greedy)", command=self.run_nearest_neighbour
        ).pack(fill="x", pady=2)
        ttk.Button(
            controls, text="Nearest Neighbour + 2-opt", command=self.run_two_opt
        ).pack(fill="x", pady=2)
        self.brute_button = ttk.Button(
            controls, text="Brute force (exact, small n)", command=self.run_brute_force
        )
        self.brute_button.pack(fill="x", pady=2)
        ttk.Button(controls, text="Compare all", command=self.run_compare).pack(
            fill="x", pady=2
        )

        ttk.Separator(controls, orient="horizontal").pack(fill="x", pady=8)

        ttk.Label(controls, text="Map", font=("TkDefaultFont", 11, "bold")).pack(
            anchor="w", pady=(0, 4)
        )
        ttk.Label(
            controls,
            text="Click the map to add a customer.",
            foreground="#555555",
        ).pack(anchor="w")
        ttk.Button(controls, text="Clear route", command=self.clear_route).pack(
            fill="x", pady=2
        )
        ttk.Button(controls, text="Reset customers", command=self.reset_customers).pack(
            fill="x", pady=2
        )

        # Route summary label (updated after each run).
        self.summary_var = tk.StringVar(value="No route computed yet.")
        ttk.Label(
            controls,
            textvariable=self.summary_var,
            wraplength=260,
            foreground="#1a4d8f",
        ).pack(anchor="w", pady=(10, 0))

        # Bottom right: results log.
        log_frame = ttk.Frame(main)
        log_frame.grid(row=1, column=1, sticky="sew")
        ttk.Label(log_frame, text="Results log", font=("TkDefaultFont", 11, "bold")).pack(
            anchor="w"
        )
        self.log = tk.Text(log_frame, width=38, height=14, state="disabled", wrap="word")
        self.log.pack(fill="both", expand=True)

    # ------------------------------------------------------------------
    # Coordinate transforms: world (km) <-> canvas (pixels)
    # ------------------------------------------------------------------
    def _to_canvas(self, coordinates):
        x, y = coordinates                                  # tuple unpacking
        scale = (CANVAS_SIZE - 2 * MARGIN) / WORLD_SIZE
        px = MARGIN + x * scale
        py = CANVAS_SIZE - MARGIN - y * scale               # y axis points up
        return (px, py)                                     # tuple

    def _to_world(self, px, py):
        scale = (CANVAS_SIZE - 2 * MARGIN) / WORLD_SIZE
        x = (px - MARGIN) / scale
        y = (CANVAS_SIZE - MARGIN - py) / scale
        return (round(x, 2), round(y, 2))                   # tuple

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------
    def _redraw(self):
        self.canvas.delete("all")

        # Route lines first, so the location markers sit on top of them.
        if self.current_route is not None:
            points = [self._to_canvas(stop.coordinates) for stop in self.current_route.stops]
            for (x1, y1), (x2, y2) in zip(points, points[1:]):
                self.canvas.create_line(x1, y1, x2, y2, fill="#1a4d8f", width=2, arrow=tk.LAST)

        # Order number of each stop along the current route (dictionary).
        visit_order = {}
        if self.current_route is not None:
            for index, stop in enumerate(self.current_route.stops[:-1]):
                visit_order[stop.name] = index

        for name, coords in self.addresses.items():
            px, py = self._to_canvas(coords)
            is_depot = name == "Depot"
            colour = "#d64541" if is_depot else "#2e8b57"
            radius = 9 if is_depot else 7
            self.canvas.create_oval(
                px - radius, py - radius, px + radius, py + radius,
                fill=colour, outline="white", width=2,
            )
            label = name
            if name in visit_order and not is_depot:
                label = f"{visit_order[name]}. {name}"
            self.canvas.create_text(px, py - radius - 9, text=label, font=("TkDefaultFont", 9))

        # Legend.
        self.canvas.create_text(
            8, CANVAS_SIZE - 10, anchor="w", fill="#666666",
            text="Red = depot    Green = customer    Click map to add a stop",
            font=("TkDefaultFont", 9),
        )

    # ------------------------------------------------------------------
    # Event handlers / actions
    # ------------------------------------------------------------------
    def _on_canvas_click(self, event):
        x, y = self._to_world(event.x, event.y)
        if not (0 <= x <= WORLD_SIZE and 0 <= y <= WORLD_SIZE):
            return
        name = f"Customer {self.next_customer_id}"
        self.next_customer_id += 1
        self.addresses[name] = (x, y)
        self.current_route = None
        self.summary_var.set(f"Added {name} at ({x}, {y}). Route cleared — run again.")
        self._update_brute_force_state()
        self._redraw()

    def _build_optimiser(self):
        graph = DeliveryGraph()
        for name, coords in self.addresses.items():
            graph.add_location(name, coords)
        return RouteOptimiser(graph, depot_name="Depot")

    def run_nearest_neighbour(self):
        route = self._build_optimiser().nearest_neighbour()
        self._show_route("Nearest Neighbour", route)

    def run_two_opt(self):
        _, improved = self._build_optimiser().optimise()
        self._show_route("NN + 2-opt", improved)

    def run_brute_force(self):
        if len(self.addresses) - 1 > BRUTE_FORCE_LIMIT:
            messagebox.showwarning(
                "Too many stops",
                f"Brute force is O(n!) and only allowed for up to "
                f"{BRUTE_FORCE_LIMIT} customers. Use the heuristics instead.",
            )
            return
        route = self._build_optimiser().brute_force()
        self._show_route("Brute force (exact)", route)

    def run_compare(self):
        optimiser = self._build_optimiser()
        greedy, improved = optimiser.optimise()
        # List of (label, route) tuples to log.
        results = [("Nearest Neighbour", greedy), ("NN + 2-opt", improved)]
        if len(self.addresses) - 1 <= BRUTE_FORCE_LIMIT:
            results.append(("Brute force (exact)", optimiser.brute_force()))

        self._log_line("--- Comparison ---")
        for label, route in results:
            self._log_line(f"{label}: {route.total_distance:.2f} km")
        best_label, best_route = min(results, key=lambda pair: pair[1].total_distance)
        self._show_route(best_label, best_route, log_route=False)
        self._log_line(f"Showing best: {best_label}")
        self._log_line("")

    def clear_route(self):
        self.current_route = None
        self.summary_var.set("Route cleared.")
        self._redraw()

    def reset_customers(self):
        self.addresses = dict(DEFAULT_ADDRESSES)
        self.next_customer_id = 1
        self.current_route = None
        self.summary_var.set("Customers reset to the default map.")
        self._update_brute_force_state()
        self._redraw()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _show_route(self, label, route, log_route=True):
        self.current_route = route
        self.summary_var.set(f"{label}: {route.total_distance:.2f} km total.")
        if log_route:
            path = " -> ".join(stop.name for stop in route.stops)
            self._log_line(f"{label}: {route.total_distance:.2f} km")
            self._log_line(f"  {path}")
            self._log_line("")
        self._redraw()

    def _log_line(self, text):
        self.log.configure(state="normal")
        self.log.insert("end", text + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def _update_brute_force_state(self):
        too_many = len(self.addresses) - 1 > BRUTE_FORCE_LIMIT
        self.brute_button.state(["disabled"] if too_many else ["!disabled"])


def main():
    root = tk.Tk()
    DeliveryRouteApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()

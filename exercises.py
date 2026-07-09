"""Solutions for recursion, linked-node, and binary-tree exercises."""


def sum_to_n(n):
    """Return the sum of integers from 1..n using recursion."""
    if n < 1:
        raise ValueError("n must be >= 1")
    if n == 1:
        return 1
    return n + sum_to_n(n - 1)


def make_linked_node(value, next_node=None):
    """Create a linked-list node represented by a dictionary."""
    return {"value": value, "next": next_node}


def print_linked_values(head):
    """Print all values in a linked list from head to tail."""
    current = head
    values = []
    while current is not None:
        values.append(current["value"])
        current = current["next"]
    print(" -> ".join(str(v) for v in values))
    return values


def make_tree_node(value, left=None, right=None):
    """Create a binary-tree node represented by a dictionary."""
    return {"value": value, "left": left, "right": right}


def inorder_traversal(node):
    """Return an inorder traversal list for the binary tree."""
    if node is None:
        return []
    return (
        inorder_traversal(node["left"])
        + [node["value"]]
        + inorder_traversal(node["right"])
    )


def count_leaf_nodes(node):
    """Count leaf nodes (nodes with no children) in a binary tree."""
    if node is None:
        return 0
    if node["left"] is None and node["right"] is None:
        return 1
    return count_leaf_nodes(node["left"]) + count_leaf_nodes(node["right"])


def contains(node, target):
    """Return path from root to target as a list, or None if missing."""
    if node is None:
        return None
    if node["value"] == target:
        return [node["value"]]

    left_path = contains(node["left"], target)
    if left_path is not None:
        return [node["value"]] + left_path

    right_path = contains(node["right"], target)
    if right_path is not None:
        return [node["value"]] + right_path

    return None


if __name__ == "__main__":
    # 1) Recursive sum from 1..n
    print("sum_to_n(10):", sum_to_n(10))
    assert sum_to_n(10) == 55

    # 2) Three linked nodes + print function
    node3 = make_linked_node(30)
    node2 = make_linked_node(20, node3)
    node1 = make_linked_node(10, node2)
    linked_values = print_linked_values(node1)
    assert linked_values == [10, 20, 30]

    # 3) Build a binary tree with at least five nodes:
    #          8
    #        /   \
    #       3     10
    #      / \      \
    #     1   6      14
    tree = make_tree_node(
        8,
        make_tree_node(3, make_tree_node(1), make_tree_node(6)),
        make_tree_node(10, None, make_tree_node(14)),
    )

    # 4) Inorder traversal test
    inorder_values = inorder_traversal(tree)
    print("inorder:", inorder_values)
    assert inorder_values == [1, 3, 6, 8, 10, 14]

    # 5) Leaf-node count test
    leaf_count = count_leaf_nodes(tree)
    print("leaf count:", leaf_count)
    assert leaf_count == 3

    # 6) contains() now returns path to target
    path_to_6 = contains(tree, 6)
    path_to_42 = contains(tree, 42)
    print("path to 6:", path_to_6)
    print("path to 42:", path_to_42)
    assert path_to_6 == [8, 3, 6]
    assert path_to_42 is None

    print("All exercise checks passed.")

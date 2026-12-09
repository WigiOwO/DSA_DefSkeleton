"""Hand-built Binary Search Tree (Case Study #4).

Duplicates are allowed and placed into the right subtree (>= goes right).
No pygame imports are allowed in this module.
"""

import re
from typing import Optional


MAX_BST_NODES: int = 31


class BSTNode:
    """Single node of a Binary Search Tree holding an integer value."""

    def __init__(
        self,
        value: int,
        node_id: int,
        left: Optional["BSTNode"] = None,
        right: Optional["BSTNode"] = None,
    ) -> None:
        self.value: int = value
        self.node_id: int = node_id
        self.left: Optional[BSTNode] = left
        self.right: Optional[BSTNode] = right


class BinarySearchTree:
    """Binary Search Tree supporting duplicate integers in the right subtree."""

    def __init__(self) -> None:
        self._root: Optional[BSTNode] = None
        self._node_count: int = 0

    @property
    def root(self) -> Optional[BSTNode]:
        """Return the root node, or None if the tree is empty."""
        return self._root

    @property
    def node_count(self) -> int:
        """Return the total number of inserted nodes."""
        return self._node_count

    def clear(self) -> None:
        """Remove all nodes from the tree."""
        self._root = None
        self._node_count = 0

    def insert_with_path(self, value: int) -> tuple[BSTNode, list[BSTNode]]:
        """Insert an integer and return `(new_node, comparison_path)`.

        Values strictly smaller than the current node go left; values greater
        than or equal to the current node (including duplicates) go right.
        """
        new_node = BSTNode(value=value, node_id=self._node_count + 1)
        self._node_count += 1

        if self._root is None:
            self._root = new_node
            return new_node, []

        comparison_path: list[BSTNode] = []
        current_node = self._root
        while True:
            comparison_path.append(current_node)
            if value < current_node.value:
                if current_node.left is None:
                    current_node.left = new_node
                    return new_node, comparison_path
                current_node = current_node.left
            else:
                # Duplicates (>=) are placed in the right subtree.
                if current_node.right is None:
                    current_node.right = new_node
                    return new_node, comparison_path
                current_node = current_node.right

    def insert(self, value: int) -> BSTNode:
        """Insert an integer into the BST (duplicates go in the right subtree)."""
        new_node, _ = self.insert_with_path(value)
        return new_node

    def inorder_nodes(self) -> list[BSTNode]:
        """Return BSTNode references in In-order visiting sequence (Left, Root, Right)."""
        visited: list[BSTNode] = []
        self._collect_inorder_nodes(self._root, visited)
        return visited

    def inorder_traversal(self) -> list[int]:
        """Return all stored integers in ascending order (Left, Root, Right)."""
        return [node.value for node in self.inorder_nodes()]

    def _collect_inorder_nodes(
        self, node: Optional[BSTNode], output: list[BSTNode]
    ) -> None:
        if node is None:
            return
        self._collect_inorder_nodes(node.left, output)
        output.append(node)
        self._collect_inorder_nodes(node.right, output)

    def compute_inorder_layout(self) -> list[tuple[BSTNode, int, int]]:
        """Return `(node, inorder_rank, depth)` tuples for visual rendering.

        Using in-order rank for X guarantees horizontal separation even when
        a tree is heavily skewed, while depth determines the vertical row.
        """
        positioned_nodes: list[tuple[BSTNode, int, int]] = []
        rank_counter = [0]

        def assign_coordinates(node: Optional[BSTNode], depth: int) -> None:
            if node is None:
                return
            assign_coordinates(node.left, depth + 1)
            inorder_rank = rank_counter[0]
            rank_counter[0] += 1
            positioned_nodes.append((node, inorder_rank, depth))
            assign_coordinates(node.right, depth + 1)

        assign_coordinates(self._root, 0)
        return positioned_nodes


def parse_bst_inputs(node_count_text: str, values_text: str) -> list[int]:
    """Parse and validate node count (1..31) and integer list (comma/space separated)."""
    cleaned_count_text = node_count_text.strip()
    if not cleaned_count_text:
        raise ValueError("Please enter how many nodes you want (1 to 31).")

    try:
        node_count = int(cleaned_count_text)
    except ValueError as exc:
        raise ValueError("Node count must be a whole number.") from exc

    if node_count < 1 or node_count > MAX_BST_NODES:
        raise ValueError(f"Node count must be between 1 and {MAX_BST_NODES}.")

    cleaned_values_text = values_text.strip()
    if not cleaned_values_text:
        raise ValueError("Please enter the integer values separated by commas or spaces.")

    raw_tokens = [
        token for token in re.split(r"[\s,]+", cleaned_values_text) if token != ""
    ]

    if len(raw_tokens) != node_count:
        raise ValueError(
            f"Expected {node_count} integers, but received {len(raw_tokens)}."
        )

    parsed_values: list[int] = []
    for token in raw_tokens:
        try:
            parsed_values.append(int(token))
        except ValueError as exc:
            raise ValueError(
                f"Invalid value '{token}': only integers (e.g. -5, 0, 42) are allowed."
            ) from exc

    return parsed_values


def build_bst_from_inputs(node_count_text: str, values_text: str) -> BinarySearchTree:
    """Validate inputs and return a populated BinarySearchTree."""
    values = parse_bst_inputs(node_count_text, values_text)
    tree = BinarySearchTree()
    for value in values:
        tree.insert(value)
    return tree

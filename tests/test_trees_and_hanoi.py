"""Unit tests for Hanoi, Expression Binary Tree, BST, and pygame-free logic isolation."""

import sys
import pytest

from logic.binary_tree import (
    inorder_nodes,
    inorder_traversal,
    parse_expression_tree,
    postorder_nodes,
    postorder_traversal,
    preorder_nodes,
    preorder_traversal,
)
from logic.bst import BinarySearchTree, build_bst_from_inputs
from logic.hanoi import HanoiGame, generate_hanoi_solution


def test_logic_modules_do_not_import_pygame() -> None:
    """Architecture rule #1: core logic must stay completely free of pygame."""
    assert "pygame" not in sys.modules


def test_hanoi_rules_and_win_state() -> None:
    with pytest.raises(ValueError):
        HanoiGame(disk_count=0)
    with pytest.raises(ValueError):
        HanoiGame(disk_count=11)

    game = HanoiGame(disk_count=2)
    assert game.minimum_moves() == 3

    moved, _ = game.move_disk(0, 1)
    assert moved
    # Cannot place larger disk (2) onto smaller disk (1).
    illegal, _ = game.move_disk(0, 1)
    assert not illegal

    assert game.move_disk(0, 2)[0]
    assert game.move_disk(1, 2)[0]
    assert game.move_count == 3
    assert game.is_won()


def test_hanoi_auto_solve_produces_valid_winning_moves() -> None:
    moves = generate_hanoi_solution(4)
    assert len(moves) == 15
    game = HanoiGame(disk_count=4)
    for src, dst in moves:
        moved, _ = game.move_disk(src, dst)
        assert moved
    assert game.is_won()


def test_expression_tree_mandatory_acceptance_case() -> None:
    """Mandatory test: A+B^C/D*E^F-G*H structure and In/Pre/Post-order sequences."""
    root, node_count = parse_expression_tree("A+B^C/D*E^F-G*H")
    assert node_count == 15
    assert root.value == "-"

    assert root.left is not None and root.left.value == "+"
    assert root.left.left is not None and root.left.left.value == "A"
    assert root.left.right is not None and root.left.right.value == "*"

    assert root.right is not None and root.right.value == "*"
    assert root.right.left is not None and root.right.left.value == "G"
    assert root.right.right is not None and root.right.right.value == "H"

    assert "".join(inorder_traversal(root)) == "A+B^C/D*E^F-G*H"
    assert "".join(preorder_traversal(root)) == "-+A*/^BCD^EF*GH"
    assert "".join(postorder_traversal(root)) == "ABC^D/EF^*+GH*-"

    # Visiting-order node functions must match label traversals.
    assert [node.value for node in inorder_nodes(root)] == inorder_traversal(root)
    assert [node.value for node in preorder_nodes(root)] == preorder_traversal(root)
    assert [node.value for node in postorder_nodes(root)] == postorder_traversal(root)


def test_expression_tree_parentheses_decimals_and_right_associative_power() -> None:
    root, _ = parse_expression_tree("(A + B) * C")
    assert "".join(preorder_traversal(root)) == "*+ABC"
    assert "".join(postorder_traversal(root)) == "AB+C*"

    power_root, _ = parse_expression_tree("A^B^C")
    assert "".join(preorder_traversal(power_root)) == "^A^BC"

    num_root, count = parse_expression_tree("12.5 + 3 * (4 - 1)")
    assert count == 7
    assert preorder_traversal(num_root) == ["+", "12.5", "*", "3", "-", "4", "1"]


@pytest.mark.parametrize(
    "bad_expr",
    [
        "",
        "   ",
        "A + $",
        "(A + B",
        "A + B)",
        "()",
        "A ++ B",
        "AB",
        "12 A",
        "+A + B",
        "A + B *",
        "-A + B",
        "(-A) + B",
        "A * -B",
        "+".join(["A"] * 17),  # 17 operands + 16 '+' = 33 nodes (> 31 limit)
    ],
)
def test_expression_tree_validation_rejects_invalid_inputs(bad_expr: str) -> None:
    with pytest.raises(ValueError):
        parse_expression_tree(bad_expr)


def test_bst_duplicates_go_right_and_inorder_is_sorted() -> None:
    tree = build_bst_from_inputs("6", "10, 5, 10, -3, 15, 5")
    assert tree.inorder_traversal() == [-3, 5, 5, 10, 10, 15]
    assert [node.value for node in tree.inorder_nodes()] == [-3, 5, 5, 10, 10, 15]
    assert tree.root is not None
    assert tree.root.right is not None
    assert tree.root.right.value == 10

    with pytest.raises(ValueError):
        build_bst_from_inputs("2", "10, 3.5")


def test_bst_insert_with_path_records_comparison_chain() -> None:
    tree = BinarySearchTree()
    n1, p1 = tree.insert_with_path(50)
    assert p1 == []
    _, p2 = tree.insert_with_path(30)
    assert [node.value for node in p2] == [50]
    _, p3 = tree.insert_with_path(40)
    assert [node.value for node in p3] == [50, 30]
    assert n1.value == 50

"""Hand-built Infix Expression Tree parser, layout helper, and traversals (Case Study #3).

Supports operands (single letters or numbers), binary operators (+, -, *, /, ^),
and grouping parentheses (). No pygame imports are allowed in this module.
"""

from dataclasses import dataclass
from typing import Optional

from logic.stack import Stack


MAX_EXPRESSION_NODES: int = 31

OPERATOR_PRECEDENCE: dict[str, int] = {
    "+": 1,
    "-": 1,
    "*": 2,
    "/": 2,
    "^": 3,
}

RIGHT_ASSOCIATIVE_OPERATORS: set[str] = {"^"}


class BinaryTreeNode:
    """Single node of a Binary Expression Tree holding an operator or operand."""

    def __init__(
        self,
        value: str,
        node_id: int = 0,
        left: Optional["BinaryTreeNode"] = None,
        right: Optional["BinaryTreeNode"] = None,
    ) -> None:
        self.value: str = value
        self.node_id: int = node_id
        self.left: Optional[BinaryTreeNode] = left
        self.right: Optional[BinaryTreeNode] = right


@dataclass(frozen=True)
class Token:
    """Lexical token extracted from an infix expression."""

    kind: str  # "operand", "operator", "lparen", "rparen"
    text: str
    position: int


def tokenize_expression(expression: str) -> list[Token]:
    """Convert an infix expression string into validated lexical tokens.

    Rules:
    - Whitespace is ignored.
    - Each single letter (A-Z, a-z) is one operand token.
    - A contiguous run of digits with at most one decimal point is one number token.
    - Operators are +, -, *, /, ^.
    - Parentheses ( and ) are grouping tokens.
    """
    if not expression or not expression.strip():
        raise ValueError("Please enter an infix expression (for example: A+B*C).")

    tokens: list[Token] = []
    index = 0
    length = len(expression)

    while index < length:
        char = expression[index]

        if char.isspace():
            index += 1
            continue

        if char.isalpha():
            tokens.append(Token(kind="operand", text=char, position=index))
            index += 1
            continue

        if char.isdigit() or char == ".":
            start_index = index
            dot_count = 0
            while index < length and (expression[index].isdigit() or expression[index] == "."):
                if expression[index] == ".":
                    dot_count += 1
                index += 1

            number_text = expression[start_index:index]
            if dot_count > 1 or number_text == "." or number_text.startswith(".") or number_text.endswith("."):
                raise ValueError(
                    f"Invalid number '{number_text}' at position {start_index + 1}."
                )
            tokens.append(Token(kind="operand", text=number_text, position=start_index))
            continue

        if char in OPERATOR_PRECEDENCE:
            tokens.append(Token(kind="operator", text=char, position=index))
            index += 1
            continue

        if char == "(":
            tokens.append(Token(kind="lparen", text=char, position=index))
            index += 1
            continue

        if char == ")":
            tokens.append(Token(kind="rparen", text=char, position=index))
            index += 1
            continue

        raise ValueError(
            f"Invalid character '{char}' at position {index + 1}. "
            "Use letters, numbers, + - * / ^, and ( )."
        )

    return tokens


def validate_tokens(tokens: list[Token]) -> None:
    """Validate token sequence syntax, parentheses balance, and unary-minus rejection."""
    if not tokens:
        raise ValueError("Please enter an infix expression.")

    open_parens = 0
    expecting_operand = True
    previous_token: Optional[Token] = None

    for token in tokens:
        if expecting_operand:
            if token.kind == "operand":
                expecting_operand = False
            elif token.kind == "lparen":
                open_parens += 1
            elif token.kind == "operator":
                if token.text == "-":
                    raise ValueError(
                        f"Unary minus is not supported (found '-' at position {token.position + 1})."
                    )
                if previous_token is None:
                    raise ValueError(
                        f"Expression cannot start with operator '{token.text}'."
                    )
                if previous_token.kind == "lparen":
                    raise ValueError(
                        f"Operator '{token.text}' cannot immediately follow '(' at position {token.position + 1}."
                    )
                raise ValueError(
                    f"Two operators in a row ('{previous_token.text}' followed by '{token.text}') "
                    f"at position {token.position + 1}."
                )
            elif token.kind == "rparen":
                if previous_token is not None and previous_token.kind == "lparen":
                    raise ValueError(
                        f"Empty parentheses '()' are not allowed at position {token.position + 1}."
                    )
                if previous_token is not None and previous_token.kind == "operator":
                    raise ValueError(
                        f"Operator '{previous_token.text}' cannot precede ')' at position {token.position + 1}."
                    )
                raise ValueError(
                    f"Unexpected ')' at position {token.position + 1}."
                )
        else:
            # Expecting an operator or closing parenthesis after an operand or ')'.
            if token.kind == "operator":
                expecting_operand = True
            elif token.kind == "rparen":
                open_parens -= 1
                if open_parens < 0:
                    raise ValueError(
                        f"Unbalanced parentheses: extra ')' at position {token.position + 1}."
                    )
            elif token.kind == "operand":
                assert previous_token is not None
                if previous_token.kind == "rparen":
                    raise ValueError(
                        f"Missing operator between ')' and '{token.text}' at position {token.position + 1}."
                    )
                raise ValueError(
                    f"Two operands in a row ('{previous_token.text}' followed by '{token.text}') "
                    f"at position {token.position + 1}."
                )
            elif token.kind == "lparen":
                assert previous_token is not None
                raise ValueError(
                    f"Missing operator before '(' after '{previous_token.text}' at position {token.position + 1}."
                )

        previous_token = token

    if expecting_operand:
        assert previous_token is not None
        if previous_token.kind == "operator":
            raise ValueError(
                f"Expression cannot end with operator '{previous_token.text}'."
            )
        raise ValueError("Expression ended unexpectedly after '('.")

    if open_parens > 0:
        raise ValueError("Unbalanced parentheses: missing closing ')'.")


def _should_pop_operator(stack_top: str, incoming_op: str) -> bool:
    """Determine if an operator on the stack must bind before the incoming operator."""
    if stack_top == "(":
        return False
    top_prec = OPERATOR_PRECEDENCE[stack_top]
    incoming_prec = OPERATOR_PRECEDENCE[incoming_op]
    if incoming_op in RIGHT_ASSOCIATIVE_OPERATORS:
        return top_prec > incoming_prec
    return top_prec >= incoming_prec


def _apply_top_operator(
    operator_stack: Stack[str],
    node_stack: Stack[BinaryTreeNode],
    next_node_id: int,
) -> int:
    """Pop one operator and two child nodes to form a new internal AST node."""
    operator = operator_stack.pop()
    right_child = node_stack.pop()
    left_child = node_stack.pop()
    node_stack.push(
        BinaryTreeNode(
            value=operator,
            node_id=next_node_id,
            left=left_child,
            right=right_child,
        )
    )
    return next_node_id + 1


def parse_expression_tree(expression: str) -> tuple[BinaryTreeNode, int]:
    """Parse an infix expression into a BinaryTreeNode AST using Shunting-Yard.

    Returns `(root_node, total_node_count)`. Rejects expressions producing more
    than 31 nodes so the 1920x1080 tree visualization stays readable.
    """
    tokens = tokenize_expression(expression)
    validate_tokens(tokens)

    operator_stack: Stack[str] = Stack()
    node_stack: Stack[BinaryTreeNode] = Stack()
    next_node_id = 1

    for token in tokens:
        if token.kind == "operand":
            node_stack.push(BinaryTreeNode(value=token.text, node_id=next_node_id))
            next_node_id += 1
        elif token.kind == "lparen":
            operator_stack.push("(")
        elif token.kind == "rparen":
            while not operator_stack.is_empty() and operator_stack.peek() != "(":
                next_node_id = _apply_top_operator(operator_stack, node_stack, next_node_id)
            operator_stack.pop()  # Discard matching '('.
        elif token.kind == "operator":
            while not operator_stack.is_empty() and _should_pop_operator(
                operator_stack.peek(), token.text
            ):
                next_node_id = _apply_top_operator(operator_stack, node_stack, next_node_id)
            operator_stack.push(token.text)

    while not operator_stack.is_empty():
        next_node_id = _apply_top_operator(operator_stack, node_stack, next_node_id)

    root_node = node_stack.pop()
    total_nodes = next_node_id - 1
    if total_nodes > MAX_EXPRESSION_NODES:
        raise ValueError(
            f"Expression produces {total_nodes} nodes, which exceeds the maximum of {MAX_EXPRESSION_NODES}."
        )

    return root_node, total_nodes


def inorder_nodes(root: Optional[BinaryTreeNode]) -> list[BinaryTreeNode]:
    """Return nodes in In-order visiting sequence: Left, Root, Right."""
    if root is None:
        return []
    visited: list[BinaryTreeNode] = []
    visited.extend(inorder_nodes(root.left))
    visited.append(root)
    visited.extend(inorder_nodes(root.right))
    return visited


def preorder_nodes(root: Optional[BinaryTreeNode]) -> list[BinaryTreeNode]:
    """Return nodes in Pre-order visiting sequence: Root, Left, Right."""
    if root is None:
        return []
    visited: list[BinaryTreeNode] = [root]
    visited.extend(preorder_nodes(root.left))
    visited.extend(preorder_nodes(root.right))
    return visited


def postorder_nodes(root: Optional[BinaryTreeNode]) -> list[BinaryTreeNode]:
    """Return nodes in Post-order visiting sequence: Left, Right, Root."""
    if root is None:
        return []
    visited: list[BinaryTreeNode] = []
    visited.extend(postorder_nodes(root.left))
    visited.extend(postorder_nodes(root.right))
    visited.append(root)
    return visited


def inorder_traversal(root: Optional[BinaryTreeNode]) -> list[str]:
    """Return node labels in In-order sequence."""
    return [node.value for node in inorder_nodes(root)]


def preorder_traversal(root: Optional[BinaryTreeNode]) -> list[str]:
    """Return node labels in Pre-order sequence."""
    return [node.value for node in preorder_nodes(root)]


def postorder_traversal(root: Optional[BinaryTreeNode]) -> list[str]:
    """Return node labels in Post-order sequence."""
    return [node.value for node in postorder_nodes(root)]


def compute_tree_inorder_layout(
    root: Optional[BinaryTreeNode],
) -> list[tuple[BinaryTreeNode, int, int]]:
    """Return `(node, inorder_rank, depth)` tuples for non-overlapping rendering."""
    positioned_nodes: list[tuple[BinaryTreeNode, int, int]] = []
    rank_counter = [0]

    def assign_coordinates(node: Optional[BinaryTreeNode], depth: int) -> None:
        if node is None:
            return
        assign_coordinates(node.left, depth + 1)
        inorder_rank = rank_counter[0]
        rank_counter[0] += 1
        positioned_nodes.append((node, inorder_rank, depth))
        assign_coordinates(node.right, depth + 1)

    assign_coordinates(root, 0)
    return positioned_nodes

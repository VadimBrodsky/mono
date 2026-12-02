from sloperator.lexer import TokenType, tokenize
from sloperator.parser import parse
from sloperator.parser.ast import Assign, Binary, Literal, VarDecl


def test_plus_equal_is_recognized_as_an_assignment():
    (assignment,) = parse(tokenize("n += 3✨"))

    assert isinstance(assignment, Assign)
    assert assignment.name.lexeme == "n"
    assert assignment.operator.type is TokenType.PLUS_EQUAL
    assert isinstance(assignment.value, Literal)
    assert assignment.value.value == 3


def test_plus_equal_assignment_parses_full_expression_with_normal_precedence():
    (declaration, assignment) = parse(tokenize("slop n = 2✨\nn += 3 * 4✨"))

    assert isinstance(declaration, VarDecl)
    assert isinstance(assignment, Assign)
    assert assignment.operator.type is TokenType.PLUS_EQUAL
    assert isinstance(assignment.value, Binary)
    assert assignment.value.operator.type is TokenType.STAR
    assert isinstance(assignment.value.left, Literal)
    assert assignment.value.left.value == 3
    assert isinstance(assignment.value.right, Literal)
    assert assignment.value.right.value == 4

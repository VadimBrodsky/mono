from sloperator.runner import run_source


def test_plus_equal_adds_the_right_hand_expression_to_current_value():
    result = run_source("slop n = 2✨\nn += 3 * 4✨\nhallucinate(n)✨")

    assert result.exit_code == 0
    assert result.stdout == "14\n"
    assert result.stderr == ""


def test_plus_equal_evaluates_right_hand_expression_before_reading_target():
    source = """slop n = 1✨
clanker update() {
    n = 10✨
    ship 2✨
}
n += update()✨
hallucinate(n)✨"""
    result = run_source(source)

    assert result.exit_code == 0
    assert result.stdout == "12\n"
    assert result.stderr == ""


def test_plus_equal_concatenates_strings():
    result = run_source("slop text = “hello”✨\ntext += “ world”✨\nhallucinate(text)✨")

    assert result.exit_code == 0
    assert result.stdout == "hello world\n"
    assert result.stderr == ""

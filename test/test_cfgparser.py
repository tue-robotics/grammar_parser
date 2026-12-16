import re
import unittest
from pathlib import Path

import pytest

from grammar_parser.cfgparser import CFGParser, Conjunct, GrammarError, Option, ParseError, Rule, parse_next_atom


class TestOption(unittest.TestCase):
    def test_option_equality(self) -> None:
        option_a = Option(lsemantic='"left"', conjs=[Conjunct("left")])
        option_b = Option(lsemantic='"left"', conjs=[Conjunct("left")])

        assert option_a == option_b

    def test_option_inequality_1(self) -> None:
        option_a = Option(lsemantic='"left"', conjs=[Conjunct("left")])
        option_b = Option(lsemantic='"right"', conjs=[Conjunct("right")])

        assert option_a != option_b


class TestConjunct(unittest.TestCase):
    def test_conjunct_equality(self) -> None:
        conj_a = Conjunct(name="left", rsemantic="left")
        conj_b = Conjunct(name="left", rsemantic="left")

        assert conj_a == conj_b


class TestRule(unittest.TestCase):
    def test_rule_equality_1(self) -> None:
        rule_a = Rule(lname="SIDE", options=[Option(lsemantic='"left"', conjs=[Conjunct("left")])])
        rule_b = Rule(lname="SIDE", options=[Option(lsemantic='"left"', conjs=[Conjunct("left")])])

        assert rule_a == rule_b

    def test_from_cfg_def_1(self) -> None:
        line = """SIDE["left"] -> left"""
        rule = Rule.from_cfg_def(line)

        assert rule.lname == "SIDE"
        assert len(rule.options) == 1

        expected_option = Option(lsemantic='"left"', conjs=[Conjunct("left")])
        assert rule.options[0] == expected_option

    def test_from_cfg_def_4(self) -> None:
        line = """V_GRASP["pick-up"] -> grab | grasp | pick"""

        rule = Rule.from_cfg_def(line)

        grab_rule = Option('"pick-up"', [Conjunct("grab")])
        grasp_rule = Option('"pick-up"', [Conjunct("grasp")])
        pick_up_rule = Option('"pick-up"', [Conjunct("pick")])  # up is missing as well

        assert len(rule.options) == 3

        assert grab_rule in rule.options
        assert grasp_rule in rule.options
        assert pick_up_rule in rule.options


class TestCfgParser(unittest.TestCase):
    def test_add_rule_1(self) -> None:
        parser = CFGParser()

        assert len(parser.rules) == 0

        parser.add_rule("""SIDE["left"] -> left""")

        assert len(parser.rules) == 1

        rule = parser.rules["SIDE"]
        assert rule.lname == "SIDE"
        assert len(rule.options) == 1

        expected_option = Option(lsemantic='"left"', conjs=[Conjunct("left")])
        assert rule.options[0] == expected_option

    def test_add_rule_4(self) -> None:
        parser = CFGParser()
        parser.add_rule(
            """V_GRASP["pick-up"] -> grab | grasp | pick"""
        )  # The up after pick is missing to make this work. "ip" is probably a remaining_str or something

        rule = parser.rules["V_GRASP"]

        grab_rule = Option('"pick-up"', [Conjunct("grab")])
        grasp_rule = Option('"pick-up"', [Conjunct("grasp")])
        pick_up_rule = Option('"pick-up"', [Conjunct("pick")])  # up is missing as well

        assert len(rule.options) == 3

        assert grab_rule in rule.options
        assert grasp_rule in rule.options
        assert pick_up_rule in rule.options


class TestParseNextAtom(unittest.TestCase):
    def test_parse_next_atom_1(self) -> None:
        name, semantics, remaining = parse_next_atom("""SIDE["left"]""")

        assert name == "SIDE"
        assert semantics == '"left"'
        assert remaining == ""

    def test_parse_next_atom_2(self) -> None:
        name, semantics, remaining = parse_next_atom("""VP["action": A]""")

        assert name == "VP"
        assert semantics == '"action": A'
        assert remaining == ""

    def test_parse_next_atom_3(self) -> None:
        name, semantics, remaining = parse_next_atom("""VP["action": "arm-goal", "symbolic": "reset", "side": S]""")

        assert name == "VP"
        assert semantics == '"action": "arm-goal", "symbolic": "reset", "side": S'
        assert remaining == ""


def normalize_string(text: str) -> str:
    """Normalize a multi-line string.

    :param text: Multi-line text string.
    :type  text: str

    :return: Text string containing normalized lines.
    :rtype:  str

    Normalized lines means:
    - Lines have been shifted to the left margin as far as possible.
    - Lines have no trailing whitespace.
    - Text has no leading or trailing empty lines.
    """
    lead_white_pat = re.compile("^( +)[^ ]")
    lines = [line.rstrip() for line in text.split("\n")]

    # Find trailing empty lines.
    last = len(lines) - 1
    while last >= 0 and lines[last] == "":
        last = last - 1
    if last < 0:
        return ""

    # Find leading empty lines.
    first = 0
    while lines[first] == "":
        first = first + 1

    lines = lines[first : last + 1]

    # Strip common whitespace.
    common_length = None
    for line in lines:
        m = lead_white_pat.match(line)
        if m:
            lead_length = len(m.group(1))
            if common_length is None or lead_length < common_length:
                common_length = lead_length

    if common_length:
        for i, line in enumerate(lines):
            if line != "":
                lines[i] = line[common_length:]

    return "\n".join(lines)


class TestSingleRule(unittest.TestCase):
    def setUp(self) -> None:  # noqa: N802
        grammar = normalize_string("""
            T[{"key":"value"}] -> a b c
            """)

        self.target_rule = "T"
        self.p = CFGParser.fromstring(grammar)

    def test_single1(self) -> None:
        with pytest.raises(ParseError):
            self.p.parse_raw(self.target_rule, "")  # Missing first token "a".

    def test_single2(self) -> None:
        with pytest.raises(ParseError):
            self.p.parse_raw(self.target_rule, "a")  # Missing second token "b".

    def test_single3(self) -> None:
        with pytest.raises(ParseError):
            self.p.parse_raw(self.target_rule, "b")  # Incorrect first token.

    def test_single4(self) -> None:
        with pytest.raises(ParseError):
            self.p.parse_raw(self.target_rule, "q")  # Incorrect first token.

    def test_single5(self) -> None:
        with pytest.raises(ParseError):
            self.p.parse_raw(self.target_rule, "a b")  # Missing third token.

    def test_single6(self) -> None:
        with pytest.raises(ParseError):
            self.p.parse_raw(self.target_rule, "a b c d")  # Too many words.

    def test_single7(self) -> None:
        assert self.p.parse_raw(self.target_rule, "a b c") == {"key": "value"}


class TestSubrules(unittest.TestCase):
    def setUp(self) -> None:  # noqa: N802
        grammar = normalize_string("""
            T[X] -> A[X] | B[X]
            A["a"] -> p
            B["b"] -> q
        """)

        self.target_rule = "T"
        self.p = CFGParser.fromstring(grammar)

    def test_sub1(self) -> None:
        assert self.p.parse_raw(self.target_rule, "p") == "a"

    def test_sub2(self) -> None:
        assert self.p.parse_raw(self.target_rule, "q") == "b"


class TestEmptySubrules(unittest.TestCase):
    def setUp(self) -> None:  # noqa: N802
        grammar = normalize_string("""
            T[X] -> A[X] | B[X]
            A["a"] -> p D
            B["b"] -> q E
            D -> | r
            E -> r |
        """)

        self.target_rule = "T"
        self.p = CFGParser.fromstring(grammar)

    def test_empty_subrule1(self) -> None:
        assert self.p.parse_raw(self.target_rule, "p") == "a"  # D reduces to empty.

    def test_empty_subrule2(self) -> None:
        assert self.p.parse_raw(self.target_rule, "q") == "b"  # E reduces to empty.

    def test_empty_subrule3(self) -> None:
        assert self.p.parse_raw(self.target_rule, "p r") == "a"

    def test_empty_subrule4(self) -> None:
        assert self.p.parse_raw(self.target_rule, "q r") == "b"

    def test_empty_subrule5(self) -> None:
        with pytest.raises(ParseError):
            self.p.parse_raw(self.target_rule, "q x")  # Incorrect second token.


class TestComplexGrammar(unittest.TestCase):
    def setUp(self) -> None:  # noqa: N802
        self.target_rule = "T"

        path = (Path(__file__).parent / "eegpsr_grammar.fcfg").resolve().as_posix()
        self.p = CFGParser.fromfile(path)

    def test_eegpsr_1(self) -> None:
        sentence = "answer a question"
        expected = {"actions": [{"action": "answer-question"}]}

        actual = self.p.parse(self.target_rule, sentence)

        assert expected == actual

    def test_eegpsr_2(self) -> None:
        sentence = "could you please find rein near the living room"
        expected = {"actions": [{"action": "find", "entity": {"loc": {"id": {"id": "livingroom"}}, "type": "person"}}]}

        actual = self.p.parse(self.target_rule, sentence)

        assert expected == actual

    def test_eegpsr_3(self) -> None:
        sentence = "robot exit the arena"
        expected = {"actions": [{"action": "exit"}]}

        actual = self.p.parse(self.target_rule, sentence)

        assert expected == actual

    def test_eegpsr_4(self) -> None:
        sentence = "could you please deliver me the cans"
        expected = {"actions": [{"action": "bring", "to": {"special": "operator"}, "entity": {"cat": "cans"}}]}

        actual = self.p.parse(self.target_rule, sentence)

        assert expected == actual

    def test_eegpsr_5(self) -> None:
        # This sentence does not make any common-sense but grammar-wise it does
        sentence = (
            "could you put the coke which is on the living room in the couch reach the living room and answer her"
            " question"
        )
        expected = {
            "actions": [
                {"action": "bring", "to": {"id": "couch"}},
                {"action": "navigate", "entity": {"id": {"id": "livingroom"}}},
                {"action": "answer-question"},
            ]
        }

        actual = self.p.parse(self.target_rule, sentence)

        assert expected == actual


class TestGrammarErrors(unittest.TestCase):
    def test_missing_rule(self) -> None:
        with pytest.raises(GrammarError, match="Rule 'B' is missing"):
            CFGParser.fromstring("A -> B")

    def test_missing_function(self) -> None:
        with pytest.raises(GrammarError, match="Function 'f' is missing"):
            CFGParser.fromstring("A -> $f")

    def test_missing_arrow(self) -> None:
        with pytest.raises(GrammarError, match="arrows"):
            CFGParser.fromstring("A B")

    def test_missing_bracket(self) -> None:
        with pytest.raises(GrammarError, match="Missing ']'"):
            parse_next_atom("A[X b")

    def test_unknown_target(self) -> None:
        parser = CFGParser.fromstring("A -> a")
        with pytest.raises(GrammarError, match="Target B not present"):
            parser.parse_raw("B", "a")
        assert parser.parse("B", "a") == {}


class TestKeywordOnly(unittest.TestCase):
    def test_conjunct_is_variable(self) -> None:
        assert Conjunct("A", "", is_variable=True).is_variable
        with pytest.raises(TypeError):
            Conjunct("A", "", True)  # type: ignore[misc, unused-ignore]  # noqa: FBT003

    def test_parse_debug(self) -> None:
        parser = CFGParser.fromstring('A["x"] -> a')
        assert parser.parse("A", "a", debug=True) == "x"
        with pytest.raises(TypeError):
            parser.parse_raw("A", "a", True)  # type: ignore[misc, unused-ignore]  # noqa: FBT003

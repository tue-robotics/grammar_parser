# Migrating to the ROS 2 version

The ROS 2 version of `grammar_parser` is on `master`. The ROS 1 version is on the `ros1` branch.

Imports stay the same: `from grammar_parser.cfgparser import CFGParser`. The parser no longer needs `rospy`.
It logs through `rclpy.logging`, which works without `rclpy.init()`.

## API changes

### Boolean arguments are keyword-only

`Conjunct`'s `is_variable` and the `debug` of `CFGParser.parse` and `CFGParser.parse_raw` can no longer be passed by
position. A positional `True` raises `TypeError`.

```python
# ROS 1
Conjunct("VP", "X", True)
parser.parse("T", sentence, True)
parser.parse_raw("T", sentence, True)

# ROS 2
Conjunct("VP", "X", is_variable=True)
parser.parse("T", sentence, debug=True)
parser.parse_raw("T", sentence, debug=True)
```

### Grammar problems raise `GrammarError`

Every problem in the grammar, or with the target rule, raises `cfgparser.GrammarError`:

| Problem | ROS 1 | ROS 2 |
|---|---|---|
| A rule without `' -> '` | `Exception` | `GrammarError` |
| A variable without its `]` | `Exception` | `GrammarError` |
| `fromstring`/`fromfile`/`check_rules`: a referenced rule or `$function` that doesn't exist | `AssertionError` | `GrammarError` |
| `parse_raw`, `get_unwrapped`, `verify`: a target that isn't a rule | `Exception` | `GrammarError` |

`GrammarError` derives from `Exception`, so `except Exception` still catches all of these. `except AssertionError` no
longer catches a missing rule or function: catch `GrammarError`. A failed sentence still raises `ParseError`.

### `parse` with an unknown target returns `{}`

`parse` hides grammar and parse errors: it logs them and returns `{}`. It now does the same for a target that isn't a
rule, which used to raise `Exception`. Use `parse_raw` to get the exception.

### `bcolors` is renamed to `BColors`

```python
# ROS 1
from grammar_parser.cfgparser import bcolors

# ROS 2
from grammar_parser.cfgparser import BColors
```

## Command line tools

`test_grammar` (was `test/test_grammar.py`) and `visualize` are installed as package executables:

```bash
ros2 run grammar_parser test_grammar <target> --grammar-file <file> --sentence "<sentence>"
ros2 run grammar_parser visualize <grammar file> <target> <depth>
```

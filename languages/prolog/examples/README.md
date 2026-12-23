# Task D: concept examples

Five programs that show the main ideas of logic programming. None of them reads stdin. Each one's exact output is in `expected/`, and `tests/test_prolog_module.py` checks every example against it.

| File | Concept | Expected output |
|---|---|---|
| [01_facts_rules.pl](01_facts_rules.pl) | Facts and rules: a family database, derived relations | [expected](expected/01_facts_rules.txt) |
| [02_recursion.pl](02_recursion.pl) | Recursion: factorial, Fibonacci, ancestor, countdown | [expected](expected/02_recursion.txt) |
| [03_lists.pl](03_lists.pl) | Lists: length, sum, append, reverse, member, append run backwards | [expected](expected/03_lists.txt) |
| [04_backtracking.pl](04_backtracking.pl) | Backtracking: map colouring, findall, forall, cut | [expected](expected/04_backtracking.txt) |
| [05_unification.pl](05_unification.pl) | Unification: structures, lists, failure cases, occurs check, shared variables | [expected](expected/05_unification.txt) |

Run one through the module from the repository root:

```sh
python3 -c 'import json,sys; print(json.dumps({"language":"prolog","source_code":open(sys.argv[1]).read(),"stdin":""}))' \
  languages/prolog/examples/01_facts_rules.pl | languages/prolog/execute
```

Or with SWI-Prolog installed locally: `swipl -q -g main -t halt languages/prolog/examples/01_facts_rules.pl`.

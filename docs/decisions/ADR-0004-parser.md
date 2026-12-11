# ADR-0004: tree-sitter 0.26.1 + tree-sitter-python 0.25.0 for Ferret; stdlib `ast` for the eval

Status: accepted (2026-11-28)

**Context.** Ferret must parse code with syntax errors and stay multi-language-ready.
The eval must not share code with the system it judges.

**Decision.** Ferret: `tree-sitter==0.26.1`, `tree-sitter-python==0.25.0` (prebuilt abi3
wheels for Windows/macOS/Linux). Verified on REF-LAPTOP on 2026-11-24:

```python
import tree_sitter_python as tsp
from tree_sitter import Language, Parser, Query, QueryCursor

LANG = Language(tsp.language())
tree = Parser(LANG).parse(source_bytes)  # bytes, not str
caps = QueryCursor(Query(LANG, QUERY_TEXT)).captures(tree.root_node)  # dict[str, list[Node]]
node.start_point.row + 1  # 1-based line
node.child_by_field_name("name").text.decode()  # function/class name
```

`decorated_definition` wraps a `function_definition`/`class_definition`; the unit span
starts at the `decorated_definition` start row. `tree_sitter_python.TAGS_QUERY` provides
`definition.function`, `definition.class`, `reference.call` captures [R:stack].

Eval (`eval/funcmap.py`): stdlib `ast` (Python 3.11), independent of Ferret.

**API traps (older docs are wrong):** `Language(path, name)`, `Language.build_library`,
`parser.set_language`, `Language.query()` and `query.captures()` on `Query` are all
removed. Use exactly the snippet above.

**Rejected.** `tree-sitter-language-pack` (downloads parsers at first use = network at
runtime) [R:stack]; `tree-sitter-languages` (unmaintained since 2024); `ast` for Ferret
(fails on syntax errors, Python-only); jedi/pyright (slow on large repos / Node runtime).

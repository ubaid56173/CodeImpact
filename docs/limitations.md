# Limitations (say these in the viva)

CodeImpact is **static guidance**, not a proof that code is correct.

- **Dynamic calls** (`getattr`, callbacks in dicts) may be **missed** (false negatives) and appear under unresolved calls.
- **Star imports** and complex relative imports are not fully resolved.
- **Type inference** only covers literals + annotations — unannotated code gets lower confidence.
- **CFG** models `if` / loops / `return` / `raise` simply; exception edge cases are incomplete.
- Findings can be **false positives** when control flow or types are more subtle than our model.

We report **severity** and **confidence** so students can discuss soundness vs completeness honestly.

# Kernel compilation repair

Run [48500788438](https://github.com/Whyme-Labs/malaysia-law-audit/actions/runs/48500788438) on Lean 4.24.0 confirmed that the relational suite and Finance Act 293 suite compile. The earlier Boolean generator failed on ten multiline rule structure literals (the continuation line violated Lean layout parsing), cascading into failed proof tactics.

This patch changes only the formatting of the ten Rule literals, emitting each as a single line with explicitly parenthesized function-valued fields. The original generated source is retained by Git at bf92dbb6b2980e129311b28f65b63bf9823f79d4. Reversing the formatting transformation reproduces its bytes exactly; no model, rule expressions, claim predicates, or theorem statements are changed. The regression checks require ten well-formed generated literals and exact source reproduction. No proof escape hatch is introduced.

Kernel success of the corrected source is pending the new runner execution. Successful compilation would certify the encoded finite-model claims only, not their legal interpretations.

# Project instructions

## General
- Write clean, readable code.
- Use clear variable and function names.
- Keep functions small and focused.
- Use type hints/types where reasonable.

## Structure
- Separate logic into functions (avoid large scripts).
- Do not duplicate code.
- Reuse existing modules when possible.
- Keep I/O (input/print/file/network access) separate from business logic.

## Error Handling
- Handle expected errors with try/except (try/catch).
- Do not suppress exceptions silently.
- Raise meaningful error messages.

## Guardrails
- Keep changes small and fix root causes.
- Do not overwrite user edits you did not just make.
- Never restore deleted code without checking why.

## Testing
- Write simple, testable functions.
- Avoid hardcoded values when possible.
- Ensure code runs without syntax errors.

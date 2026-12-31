## 1. Reading settings

- [x] 1.1 Add the `environ.Env` subclass for `int`, `float` and `bool` (D1, D2, D4); tests: text, blank, spaces, unset, valid, unknown switch word, each word in any case, the value is not in the message
- [x] 1.2 Blank means default for the four texts, and the log level in any case with its own error (D3); tests, also that `ISSUES_ENTRY_LABELS=` and `THROTTLE_ANON=` behave as before

## 2. Misspelled names

- [x] 2.1 Record the path of the `.env` file that was read and add the check `core.W005` (D5); tests: typing error, name of another program, commented line, no file read, no value in the warning

## 3. Documentation

- [x] 3.1 `.env.example`: a comment needs its own line, a value with `#` needs quotes

## 4. Checks and release

- [x] 4.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`
- [ ] 4.2 Start once with the owner's `.env`: no new warning or error
- [x] 4.3 Release housekeeping (CLAUDE.md §8); move the ideas to "Shipped" in `ideas.md`

# Tests

Cato's own tests live in `tooling/`, next to the code they test:

```bash
python -m pytest tooling/ -c tooling/pytest.ini
```

CI runs them on push and pull request (`.github/workflows/tests.yml`). Projects set
their own test command in `.claude/check.json` (`setup.sh` asks for it).

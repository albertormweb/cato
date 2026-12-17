#!/bin/sh
# Runs a cato-lite hook script with the first working Python 3 on PATH.
# On Windows "python3" may be missing or the Microsoft Store stub, so try "python" too.
for p in python3 python; do
  if "$p" -c "import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)" >/dev/null 2>&1; then
    exec "$p" "$@"
  fi
done
echo "cato-lite: no working Python 3 on PATH for the hooks" >&2
exit 1

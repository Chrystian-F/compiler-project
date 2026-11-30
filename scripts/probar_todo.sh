#!/usr/bin/env sh
# Ejecuta las pruebas fase por fase y al final todas juntas.
cd "$(dirname "$0")/.." || exit 1
PY=${PYTHON:-python3}
status=0
for fase in lexical syntax semantic ir optimizer end_to_end; do
    printf '%-12s ' "$fase"
    $PY -m pytest -q "tests/$fase" | tail -n 1 || status=1
done
echo "---- todas ----"
$PY -m pytest -q || status=1
exit $status

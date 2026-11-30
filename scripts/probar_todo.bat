@echo off
REM Ejecuta las pruebas fase por fase y al final todas juntas.
cd /d "%~dp0\.."
for %%f in (lexical syntax semantic ir optimizer end_to_end) do (
    echo == %%f ==
    python -m pytest -q tests\%%f
)
echo ---- todas ----
python -m pytest -q

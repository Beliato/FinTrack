@echo off
REM Arranca PostgreSQL (instalado via conda en pgdata_fintrack)
set PGDATA=%USERPROFILE%\pgdata_fintrack

pg_ctl -D "%PGDATA%" status >nul 2>&1
if errorlevel 1 (
    echo Iniciando PostgreSQL...
    pg_ctl -D "%PGDATA%" -l "%PGDATA%\pg.log" start
    timeout /t 2 >nul
    echo PostgreSQL listo en puerto 5432
) else (
    echo PostgreSQL ya esta corriendo
)

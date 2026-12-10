@echo off

set PGPASSWORD=muzica_pass_2026
set DB_NAME=magazin_muzica_db
set DB_USER=luca_muzica
set DB_HOST=localhost
set DB_PORT=5432

for /f "tokens=2 delims==" %%I in ('wmic os get localdatetime /value') do set DT=%%I
set FISIER=backup_%DT:~0,8%_%DT:~8,6%.sql

pg_dump -h %DB_HOST% -p %DB_PORT% -U %DB_USER% -d %DB_NAME% ^
    --data-only --inserts --column-inserts --no-owner ^
    --table="django.magazin_muzica_*" -f %FISIER%

if %ERRORLEVEL% equ 0 (
    echo Backup creat: %FISIER%
) else (
    echo Eroare la crearea backup-ului!
)

# backend/check_nulls.py
import pathlib
bad = []
for p in pathlib.Path("app").rglob("*.py"):
    b = p.read_bytes()
    if b"\x00" in b:
        bad.append(p)
for p in bad:
    print("NUL bytes in:", p)
print("Done. Found", len(bad), "files.")

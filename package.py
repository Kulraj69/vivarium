from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
out=Path('dist/Vivarium.zip')
with ZipFile(out,'w',compression=ZIP_DEFLATED) as z:
    for p in list(Path('dist').glob('*'))+list(Path('data').glob('*'))+[Path(s) for s in ('README.md','server.py','test.cjs','test_server.py','simulate.cjs')]:
        if p.is_file() and p!=out and p.name not in ("mill.png","valley.png"):
            z.write(p,str(Path('Vivarium')/p))
with ZipFile(out) as z:
    assert z.testzip() is None
    print(z.namelist())

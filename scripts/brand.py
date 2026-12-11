#!/usr/bin/env python3
from pathlib import Path
import re
import sys
root=Path(sys.argv[1])
changed=[]
for path in (root/'mobile/android/fenix/app/src').glob('**/res/values*/*.xml'):
    original=path.read_text()
    result,n=re.subn(r'(<string\b[^>]*\bname="app_name"[^>]*>).*?(</string>)',r'\g<1>Claude Firefox\g<2>',original,flags=re.S)
    if n:
        path.write_text(result)
        changed.append(str(path.relative_to(root)))
assert changed,'No app_name resources found'
print('Branded app_name resources:', ', '.join(changed))

# prep.py <tree>: leave only code and build files, buildable with public artifacts (experiment copy)
import re,sys,shutil,pathlib
r=pathlib.Path(sys.argv[1])
KEEP={'.git','gradle','build.gradle','settings.gradle','gradle.properties','checkstyle','config','storage','credentials','server','sample','openapi-annotations','openapi-generator','aidial-core-plugin-api','aidial-core-plugin-bom','plugin-samples','.gitignore'}
for p in r.iterdir():
    if p.name not in KEEP: shutil.rmtree(p) if p.is_dir() else p.unlink()
for p in list(r.rglob('*.md')): p.unlink()
b=r/'build.gradle'; t=b.read_text()
t2=re.sub(r"        maven \{\n            url = uri\(\"https://maven\.pkg\.github\.com/epam/jclouds\"\).*?\n        \}\n","",t,flags=re.S)
assert t2!=t; b.write_text(t2)
g=r/'gradle.properties'; g.write_text(re.sub(r'(apache_jclouds_version=).*',r'\g<1>2.7.0',g.read_text()))
# the build packs the OpenAPI document; a stub stands in for it, because it is a specification
(r/'docs').mkdir(); (r/'docs/open_api_core.yaml').write_text('openapi: 3.0.0\ninfo: {title: stub, version: "0"}\npaths: {}\n')

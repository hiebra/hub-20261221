"""make_configs.py <installed llm-wiki config home> <out dir>: OpenCode configs 'wiki' and 'plain'.
Both get the same tools and the same base instructions; 'wiki' adds llm-wiki and the wiki hint.
'qmd' is 'wiki' plus a qmd index of the wiki.
'compile' is used only to build and update the wiki."""
import json,shutil,sys,pathlib
src,out=pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2])
BASE="""You are working on a Java Gradle project in the current directory.
Implement the requested change completely in the production code, and add or update tests for it.
There is no network. Compile with `gradle :server:compileJava`; run one test class with
`gradle :server:test --tests '*SomeTest'`. The full suite is slow: run only the classes you need.
Work on your own until the change is finished; nobody can answer questions.
"""
WIKI="""This project has a local LLM wiki in `.wiki/`: a compiled, up-to-date summary of this source code.
Consult it first, with the `wiki-manager` skill and/or the wiki commands, to locate and understand the code the
change affects, before you explore the source. Subagents must do the same.
Do not modify `.wiki/`.
"""
QMD="""The wiki is indexed with qmd, a local search engine. Find articles with `qmd search "<keywords>" -n 5`
(full text) or `qmd vsearch "<question>" -n 5` (semantic), and read one with `qmd get "<path from the results>"`.
"""
for n in ('wiki','qmd','plain','compile'):
    h=out/n/'opencode'; shutil.rmtree(out/n,ignore_errors=True)
    if n!='plain': shutil.copytree(src/'opencode',h,symlinks=True)
    else: h.mkdir(parents=True)
    for f in h.rglob('*'):   # the installer wrote absolute paths
        if f.is_file() and not f.is_symlink():
            try: t=f.read_text()
            except UnicodeDecodeError: continue
            if str(src) in t: f.write_text(t.replace(str(src),str(out/n)))
    (h/'instructions.md').write_text({'wiki':BASE+WIKI,'qmd':BASE+WIKI+QMD,'plain':BASE,'compile':'Work on your own until finished; nobody can answer questions.\n'}[n])
    m='opencode-go/qwen3.8-flash'
    json.dump({"$schema":"https://opencode.ai/config.json","autoupdate":False,"share":"disabled","model":m,"small_model":m,
      "instructions":[str(h/'instructions.md')],
      "permission":{"*":"allow","webfetch":"deny","websearch":"deny","question":"deny","external_directory":{"*":"allow"}}},open(h/'opencode.json','w'),indent=1)

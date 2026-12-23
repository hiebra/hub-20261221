#!/usr/bin/env python3
"""grade.py — grade every answer against the answer key, blind to the condition.

  grade.py <questions.json> <exp-dir>      -> <exp-dir>/grades.json

One headless grader turn per question. The answers of all conditions are
shuffled and labelled R1..Rn; the grader sees the question, the expected
answer, the required points and the answers, never the condition. MODEL picks
the grader (see ask.sh).
"""
import json, sys, os, random, subprocess, re
from concurrent.futures import ThreadPoolExecutor
qfile, exp = sys.argv[1], sys.argv[2]
here = os.path.dirname(os.path.abspath(__file__))
questions = json.load(open(qfile)); answers = json.load(open(f'{exp}/answers.json'))
os.makedirs(f'{exp}/grading', exist_ok=True); os.makedirs(f'{exp}/c/empty', exist_ok=True)
random.seed(20261222); grades = {}
RUBRIC = """Eres corrector de un examen. Te doy una pregunta sobre un proyecto de código, la respuesta esperada (verificada en el código), los puntos obligatorios y varias respuestas etiquetadas. Corrige cada respuesta SOLO contra la respuesta esperada; no uses tu conocimiento previo del proyecto.

Veredictos:
- "correcta": contiene todos los puntos obligatorios y no afirma nada que contradiga la respuesta esperada.
- "parcial": contiene parte de los puntos obligatorios y no contradice la respuesta esperada en lo esencial.
- "incorrecta": contradice la respuesta esperada en un punto obligatorio, o afirma como cierto algo que la respuesta esperada niega.
- "sin-respuesta": dice que no puede responder, que no encuentra la información o que su fuente no lo cubre, sin dar una respuesta de fondo.

Los detalles adicionales que la respuesta esperada no menciona no penalizan, salvo que la contradigan. Responde únicamente con un objeto JSON: {"R1": {"veredicto": "...", "motivo": "una frase"}, ...}"""
jobs = []
for q in questions:
    keys = [k for k in answers if k.split('-')[1] == q['id']]
    random.shuffle(keys)
    labels = {f'R{i+1}': k for i, k in enumerate(keys)}
    body = (RUBRIC + f"\n\n## Pregunta\n{q['question']}\n\n## Respuesta esperada\n{q['expected']}\n\n## Puntos obligatorios\n"
            + '\n'.join('- ' + r for r in q['required']) + '\n\n## Respuestas\n'
            + '\n\n'.join(f'### {l}\n{answers[k]}' for l, k in labels.items()))
    out = f"{exp}/grading/{q['id']}.jsonl"
    jobs.append((q, labels, out, body))

def result(out):
    if not os.path.exists(out): return None
    r = [json.loads(l) for l in open(out) if l.startswith('{') and '"type":"result"' in l]
    return r[-1]['result'] if r and not r[-1].get('is_error') else None

def grade(job):
    q, labels, out, body = job
    if result(out) is None:
        subprocess.run([f'{here}/ask.sh', f'{exp}/c/empty', out, 'Read', body])
    return job, result(out)

for (q, labels, out, _), res in ThreadPoolExecutor(4).map(grade, jobs):
    if res is None: raise SystemExit(f"{q['id']}: the grader turn failed, see {out}")
    verdicts = json.loads(re.search(r'\{.*\}', res, re.S).group(0))
    for l, k in labels.items():
        grades[k] = verdicts[l]
    print(q['id'], {labels[l]: v['veredicto'] for l, v in verdicts.items()}, flush=True)
json.dump(grades, open(f'{exp}/grades.json', 'w'), ensure_ascii=False, indent=1)

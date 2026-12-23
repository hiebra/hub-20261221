"""progress.py <events.jsonl>...: steps, cost, tokens and tool use of OpenCode runs"""
import json,sys,collections
for f in sys.argv[1:]:
    n=c=i=o=0; t=collections.Counter(); last=''
    for l in open(f):
        try: e=json.loads(l)
        except ValueError: continue
        p=e.get('part',{})
        if e['type']=='step_finish':
            k=p['tokens']; n+=1; c+=p.get('cost',0); i+=k['input']+k['cache']['read']+k['cache']['write']; o+=k['output']+k.get('reasoning',0)
        elif e['type']=='tool_use': t[p['tool']]+=1; last=p['tool']+' '+json.dumps(p['state'].get('input',{}))[:140]
        elif e['type']=='text': last='text '+p['text'][:140].replace('\n',' ')
        elif e['type']=='error': last='ERROR '+json.dumps(e)[:300]
    print(f.split('/')[-2],f'steps={n} cost={c:.4f} in={i} out={o}',dict(t),'|',last)

"""relay.py out <sock>: CONNECT proxy on a unix socket that only lets the allowed hosts through to $UPSTREAM (host:port)
   relay.py in <sock> <port>: inside the network namespace, 127.0.0.1:<port> -> the unix socket"""
import asyncio,os,sys
ALLOW={'opencode.ai:443'}
async def pipe(r,w):
    try:
        while (b:=await r.read(65536)): w.write(b); await w.drain()
    except Exception: pass
    finally:
        try: w.close()
        except Exception: pass
async def out(r,w):
    try: head=await r.readuntil(b'\r\n\r\n')
    except Exception: w.close(); return
    m,t,*_=head.split(b'\r\n')[0].decode().split()
    if m!='CONNECT' or t not in ALLOW:
        print('DENY',m,t,flush=True); w.write(b'HTTP/1.1 403 Forbidden\r\n\r\n'); await w.drain(); w.close(); return
    h,p=os.environ['UPSTREAM'].rsplit(':',1); ur,uw=await asyncio.open_connection(h,int(p)); uw.write(head); await uw.drain()
    await asyncio.gather(pipe(r,uw),pipe(ur,w))
async def inn(r,w):
    ur,uw=await asyncio.open_unix_connection(sys.argv[2]); await asyncio.gather(pipe(r,uw),pipe(ur,w))
async def main():
    s=await (asyncio.start_unix_server(out,sys.argv[2]) if sys.argv[1]=='out' else asyncio.start_server(inn,'127.0.0.1',int(sys.argv[3])))
    await s.serve_forever()
asyncio.run(main())

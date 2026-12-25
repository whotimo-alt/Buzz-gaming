"""Roof Rush - LAN momentum racer. Run: python roofrush.py"""
import asyncio, base64, hashlib, json, os, random, socket, struct

PORT = int(os.environ.get("PORT", 8000))
PAGE = r"""<!doctype html><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1,maximum-scale=1,minimum-scale=1,user-scalable=no,viewport-fit=cover">
<title>Roof Rush</title>
<style>
html,body{position:fixed;inset:0;margin:0;width:100%;height:100%;overflow:hidden;background:#3b2d75;font:600 16px system-ui;
touch-action:none;overscroll-behavior:none;user-select:none;-webkit-user-select:none}
canvas{position:fixed;inset:0;width:100%;height:100%;touch-action:none}
button,#stick{position:fixed;border:0;border-radius:50%;background:#fff3;color:#fff;font:700 17px system-ui;touch-action:none}
#stick{left:calc(24px + env(safe-area-inset-left));bottom:calc(24px + env(safe-area-inset-bottom));width:130px;height:130px}
#knob{position:absolute;left:40px;top:40px;width:50px;height:50px;border-radius:50%;background:#ffd23f}
#J,#H{width:82px;height:82px;right:calc(24px + env(safe-area-inset-right));bottom:calc(24px + env(safe-area-inset-bottom))}
#H{right:calc(118px + env(safe-area-inset-right));bottom:calc(60px + env(safe-area-inset-bottom))}
#G{top:calc(10px + env(safe-area-inset-top));right:calc(10px + env(safe-area-inset-right));border-radius:8px;padding:12px 18px;background:#ffd23f;color:#241b4a}
</style>
<canvas id=c></canvas><div id=stick><div id=knob></div></div>
<button id=J>Jump</button><button id=H>Fire</button><button id=G>Start</button>
<script>
const g=c.getContext('2d'),name=(prompt('Your name?')||'Runner').slice(0,10);
const ws=new WebSocket((location.protocol=='https:'?'wss://':'ws://')+location.host+'/ws'),K={},COL=['#ffd23f','#3ee6c1','#ff5d8f','#6ab7ff','#b8f35a','#ff9a3c'];
let id,names={},scores={},others={},inRound=[],me=null,level=[],pads=[],t0=0,msg='Press Start',cam=0,rng,gx,gy;
const send=o=>ws.readyState==1&&ws.send(JSON.stringify(o));
ws.onopen=()=>send({t:'join',name});
ws.onclose=()=>msg='Disconnected. Refresh.';
ws.onmessage=e=>{const m=JSON.parse(e.data);
 if(m.t=='you')id=m.id;
 if(m.t=='lobby'){names=m.names;scores=m.scores}
 if(m.t=='start')reset(m);
 if(m.t=='s'){const o=others[m.id];m.dx=o?o.dx:m.x;m.dy=o?o.dy:m.y;others[m.id]=m}
 if(m.t=='end'){scores=m.scores;msg=(names[m.winner]||'Nobody')+' wins the round!';inRound=[]}
 if(m.t=='hit'&&me&&me.alive&&Math.hypot(m.x-me.x,m.y-me.y)<80){me.vx=m.dir*120;me.vy=-300;me.stun=.45}
};
function rand(){rng=(rng*48271)%2147483647;return rng/2147483647}
function gen(to){while(gx<to){
 const gap=80+rand()*80,w=350+rand()*450;gx+=gap;
 gy=Math.max(300,Math.min(500,gy+rand()*120-60));
 level.push({x:gx,y:gy,w,h:600});
 if(rand()<.6)level.push({x:gx+w*.55,y:gy-42,w:36,h:42});
 if(rand()<.4)pads.push({x:gx+w*.2,y:gy});
 gx+=w}}
function reset(m){rng=m.seed;gx=700;gy=420;level=[{x:-300,y:420,w:1000,h:600}];pads=[];others={};
 inRound=m.ids;t0=performance.now()+3000;msg='';cam=0;
 const i=m.ids.indexOf(id);
 me=i<0?null:{x:200-i*30,y:380,vx:0,vy:0,h:40,jumps:2,alive:true,face:1,stun:0,cd:0,buf:0,air:0,wall:0,wallSide:0}}
function press(k){
 if(k=='G')return send({t:'start'});
 if(!me||!me.alive||performance.now()<t0||me.stun>0)return;
 if(k=='J')me.buf=.13;
 if(k=='H'&&me.cd<=0){me.cd=2;me.vx+=me.face*180;send({t:'hit',x:me.x+me.face*30,y:me.y,dir:me.face})}}
const MAP={KeyA:'L',ArrowLeft:'L',KeyD:'R',ArrowRight:'R',KeyW:'J',Space:'J',ArrowUp:'J',KeyS:'S',ArrowDown:'S',KeyJ:'H',Enter:'G'};
onkeydown=e=>{const k=MAP[e.code];if(!k)return;e.preventDefault();if(!e.repeat)press(k);K[k]=1};
onkeyup=e=>K[MAP[e.code]]=0;
for(const k of 'JHG'){const b=document.getElementById(k);
 b.onpointerdown=e=>{e.preventDefault();press(k)}}
let finger=null;
function move(e){const r=stick.getBoundingClientRect();let x=e.clientX-r.x-65,y=e.clientY-r.y-65;
 const l=Math.max(1,Math.hypot(x,y)/45);x/=l;y/=l;
 knob.style.transform=`translate(${x}px,${y}px)`;K.L=x<-12;K.R=x>12;K.S=y>24}
function drop(){finger=null;knob.style.transform='';K.L=K.R=K.S=0}
stick.onpointerdown=e=>{finger=e.pointerId;stick.setPointerCapture(finger);move(e)};
stick.onpointermove=e=>e.pointerId==finger&&move(e);
stick.onpointerup=stick.onpointercancel=drop;
const hits=r=>me.x+24>r.x&&me.x<r.x+r.w&&me.y+me.h>r.y&&me.y<r.y+r.h;
// Detect a tall surface immediately beside the runner. Direction is the side being run against.
function wallSide(p,dir){
 if(!dir)return 0;
 for(const r of level){
  if(r.h<90)continue;
  const overlap=p.y+p.h>r.y+8&&p.y<r.y+r.h-8;
  if(!overlap)continue;
  if(dir>0&&Math.abs((p.x+24)-r.x)<11)return 1;
  if(dir<0&&Math.abs(p.x-(r.x+r.w))<11)return -1;
 }
 return 0;
}
function step(d){
 const p=me,dir=p.stun>0?0:(K.R?1:0)-(K.L?1:0),slide=!!K.S;
 p.stun-=d;p.cd-=d;p.buf-=d;
 if(p.buf>0&&p.stun<=0&&p.wall>0){
  // Jump away from the wall; the remaining normal jump can still be used afterwards.
  p.vx=-p.wallSide*440;p.vy=-680;p.face=-p.wallSide;p.jumps=Math.max(1,p.jumps);p.wall=0;p.wallSide=0;p.buf=0;p.air=1;
 }else if(p.buf>0&&p.jumps>0&&p.stun<=0){if(slide&&p.jumps==2)p.vx=Math.max(-650,Math.min(650,p.vx+p.face*90));p.vy=-620;p.jumps--;p.buf=0;p.air=1}
 const h=slide?22:40;
 p.y+=p.h-h;p.h=h;
 if(dir){p.face=dir;if(!slide&&(p.vx*dir<340))p.vx+=dir*(p.vx*dir<0?2400:1000)*d}
 if(p.jumps==2){const f=slide?80:(dir?0:1400);p.vx-=Math.sign(p.vx)*Math.min(Math.abs(p.vx),f*d);
  if(!slide&&Math.abs(p.vx)>340)p.vx-=Math.sign(p.vx)*120*d}
 // Holding toward a nearby tall wall while airborne starts/continues a short upward wall-run.
 const side=wallSide(p,dir);
 if(side&&p.jumps<2&&p.stun<=0){p.wall=.14;p.wallSide=side}
 else p.wall=Math.max(0,p.wall-d);
 if(p.wall>0){p.vy=-175;p.vx*=Math.max(0,1-1.8*d)}else p.vy+=1800*d;
 p.x+=p.vx*d;
 for(const r of level)if(hits(r)){
  if(p.y+p.h-r.y<12)p.y=r.y-p.h;
  else{p.x=p.vx>0?r.x-24:r.x+r.w;p.vx=0}}
 p.y+=p.vy*d;let ground=false;
 for(const r of level)if(hits(r)){
  if(p.vy>0){p.y=r.y-p.h;ground=true}else p.y=r.y+r.h;
  p.vy=0}
 if(ground){p.jumps=2;p.air=0}else{p.air+=d;if(p.air>.1&&p.jumps==2)p.jumps=1}
 for(const q of pads)if(ground&&Math.abs(q.x-p.x)<30&&Math.abs(q.y-p.y-p.h)<5)p.vx=560*p.face}
let last=performance.now(),acc=0,tick=0;
function frame(now){
 const d=Math.min(.1,(now-last)/1000);last=now;
 const run=inRound.length&&now>t0;
 if(run&&me&&me.alive){acc+=d;while(acc>1/120){step(1/120);acc-=1/120}}
 const live=Object.entries(others).filter(([i,o])=>o.alive&&inRound.includes(+i));
 let lead=Math.max(...live.map(([i,o])=>o.x),me&&me.alive?me.x:-1e9);
 if(lead<-1e8)lead=cam+500;
 const behind=Math.max(260,600-Math.max(0,now-t0)/1000*7);
 if(inRound.length){cam+=(lead-behind-cam)*Math.min(1,d*8);gen(cam+2000)}
 if(run&&me&&me.alive&&(me.x<lead-behind-10||me.y>650))me.alive=false;
 if(me&&inRound.length&&(tick+=d)>1/30){tick=0;send({t:'s',x:me.x,y:me.y,h:me.h,alive:me.alive})}
 const dpr=Math.min(2,devicePixelRatio||1),W=innerWidth*dpr|0,H=innerHeight*dpr|0;
 if(c.width!=W||c.height!=H){c.width=W;c.height=H}
 const z=Math.min(W/900,H/500),vw=W/z,vh=H/z,oy=vh>600?(vh-600)/2:vh-600;
 g.setTransform(z,0,0,z,0,0);
 g.fillStyle='#3b2d75';g.fillRect(0,0,vw,vh);
 g.fillStyle='#4a3a8c';for(let i=0;i<20;i++){const x=((i*140-cam*.25)%2800+2800)%2800-140;g.fillRect(x,oy+240+(i*73%150),100,vh)}
 G.hidden=inRound.length>0;
 for(const [i,o] of live){const a=Math.min(1,d*18);o.dx+=(o.x-o.dx)*a;o.dy+=(o.y-o.dy)*a}
 g.save();g.translate(-cam,oy);
 for(const r of level){g.fillStyle=r.h<100?'#ff7b54':'#17122f';g.fillRect(r.x,r.y,r.w,r.h);g.fillStyle='#8d7ae6';g.fillRect(r.x,r.y,r.w,5)}
 g.fillStyle='#3ee6c1';for(const q of pads)g.fillRect(q.x-20,q.y-6,60,6);
 const draw=(i,o)=>{g.fillStyle=o.wall?'#fff06a':COL[i%6];g.fillRect(o.x,o.y,24,o.h);if(o.wall){g.fillStyle='#fff06a';g.fillRect(o.x+(o.wallSide>0?20:-4),o.y+5,8,Math.max(8,o.h-10))}g.fillStyle='#fff';g.fillText(names[i]||'',o.x+12,o.y-8)};
 g.font='600 16px system-ui';g.textAlign='center';
 for(const [i,o] of live)draw(+i,{x:o.dx,y:o.dy,h:o.h});
 if(me&&me.alive&&inRound.length)draw(id,me);
 g.restore();
 g.fillStyle='#ff5d8f';g.fillRect(0,0,6,vh);
 g.fillStyle='#fff';g.textAlign='left';
 Object.keys(names).forEach((i,n)=>{g.fillStyle=COL[i%6];g.fillText(names[i]+': '+(scores[i]||0),20,30+n*22)});
 g.fillStyle='#fff';g.textAlign='center';g.font='800 40px system-ui';
 const c3=Math.ceil((t0-now)/1000);
 g.fillText(inRound.length&&c3>0?c3:inRound.length&&me&&!me.alive?'You are out':msg,vw/2,vh*.3);
 if(me&&me.wall>0&&me.alive){g.font='700 18px system-ui';g.fillStyle='#fff06a';g.textAlign='center';g.fillText('WALL RUN  •  JUMP TO KICK OFF',vw/2,60)}
 requestAnimationFrame(frame)}
requestAnimationFrame(frame);
</script>"""

clients, names, scores = {}, {}, {}
round_ids, alive = [], set()
next_id = 0

def send(w, obj):
    data = json.dumps(obj).encode()
    n = len(data)
    head = bytes([0x81, n]) if n < 126 else bytes([0x81, 126]) + struct.pack(">H", n)
    if not w.is_closing():
        w.write(head + data)

def cast(obj, skip=None):
    for i, w in clients.items():
        if i != skip:
            send(w, obj)

def lobby():
    cast({"t": "lobby", "names": names, "scores": scores})

def check_end():
    global round_ids
    if round_ids and len(alive) <= (1 if len(round_ids) > 1 else 0):
        winner = next(iter(alive), None)
        if winner is not None:
            scores[winner] = scores.get(winner, 0) + 1
        round_ids = []
        cast({"t": "end", "winner": winner, "scores": scores})

async def recv(r):
    a, b = await r.readexactly(2)
    n = b & 127
    if n == 126:
        n = struct.unpack(">H", await r.readexactly(2))[0]
    elif n == 127 or not b & 128:
        raise ConnectionError
    mask = await r.readexactly(4)
    data = await r.readexactly(n)
    return a & 15, bytes(c ^ mask[i % 4] for i, c in enumerate(data))

async def handle(r, w):
    global next_id, round_ids
    pid = None
    try:
        req = (await r.readuntil(b"\r\n\r\n")).decode()
        headers = {k.lower(): v.strip() for k, v in (l.split(":", 1) for l in req.split("\r\n")[1:] if ":" in l)}
        key = headers.get("sec-websocket-key")
        if not key:
            body = PAGE.encode()
            w.write(f"HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\nContent-Length: {len(body)}\r\nConnection: close\r\n\r\n".encode() + body)
            await w.drain()
            return
        accept = base64.b64encode(hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()).decode()
        w.write(f"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: {accept}\r\n\r\n".encode())
        next_id += 1
        pid = next_id
        clients[pid] = w
        send(w, {"t": "you", "id": pid})
        while True:
            op, data = await recv(r)
            if op == 8:
                break
            if op != 1:
                continue
            m = json.loads(data)
            m["id"] = pid
            if m["t"] == "join":
                names[pid] = str(m["name"])[:10]
                lobby()
            elif m["t"] == "start" and not round_ids:
                round_ids = list(names)
                alive.clear()
                alive.update(round_ids)
                cast({"t": "start", "seed": random.randint(1, 10**9), "ids": round_ids})
            elif m["t"] in ("s", "hit"):
                cast(m, skip=pid)
                if m["t"] == "s" and not m["alive"]:
                    alive.discard(pid)
                    check_end()
    except (ConnectionError, asyncio.IncompleteReadError, ValueError, KeyError):
        pass
    finally:
        if pid:
            clients.pop(pid, None)
            names.pop(pid, None)
            alive.discard(pid)
            lobby()
            check_end()
        w.close()

async def main():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
    except OSError:
        ip = "localhost"
    server = await asyncio.start_server(handle, "0.0.0.0", PORT)
    print(f"Roof Rush is running. Friends open: http://{ip}:{PORT}")
    async with server:
        await server.serve_forever()

asyncio.run(main())

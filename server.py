"""Holiday Answer Showdown. Python 3.10+, standard library only."""
import json, os, secrets, time, threading, unicodedata, re, mimetypes
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

ROOMS = {}
LOCK = threading.RLock()
DURATION = 30
ROOT = Path(__file__).resolve().parent

def norm(s):
    s=unicodedata.normalize("NFKD",s.casefold())
    return " ".join("".join(c if c.isalnum() else " " for c in s if not unicodedata.combining(c)).split())

def room_for(code):
    r=ROOMS.get(str(code).upper())
    if not r: raise ValueError("Room not found. Check the join code.")
    return r
def token(): return secrets.token_urlsafe(24)
def new_room(d):
    # expire rooms after six inactive hours
    now=time.monotonic()
    for c,r in list(ROOMS.items()):
        if now-r["touched"]>21600: del ROOMS[c]
    if len(ROOMS)>=100: raise ValueError("Server is busy. Try again later.")
    while True:
        code="".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(6))
        if code not in ROOMS: break
    r={"code":code,"key":token(),"players":{},"index":-1,"phase":"lobby","start":0,"closed":0,"accepted":set(),"solved":{},"feed":[],"touched":now}
    ROOMS[code]=r
    return {"code":code,"key":r["key"]}
def refresh(r):
    if r["phase"]=="live" and time.monotonic()-r["start"]>=DURATION:
        r["phase"]="reveal";r["closed"]=r["start"]+DURATION
def elapsed(r):
    if r["phase"]=="live": return max(0,time.monotonic()-r["start"])
    if r["phase"]=="reveal": return max(0,r["closed"]-r["start"])
    return 0
def points_for(seconds):
    return max(100,min(1000,round(1000-900*seconds/DURATION)))

def parse_answers(value):
    if not isinstance(value,str): raise ValueError("Enter accepted answers as text.")
    if len(value)>1500: raise ValueError("Answer key is too long.")
    return {norm(x) for x in re.split(r"[|\n]",value) if norm(x)}

def credit(r, f):
    """Use original submission time, and keep only the best correct answer per player."""
    pid=f["player"]
    points=f["potential"]
    previous=r["solved"].get(pid,0)
    f.update(correct=True,points=points)
    if points>previous:
        p=next(p for p in r["players"].values() if p["id"]==pid)
        p["score"]+=points-previous
        r["solved"][pid]=points

def state(r,key=""):
    refresh(r)
    live=r["phase"]=="live"
    data={"code":r["code"],"phase":r["phase"],"number":r["index"]+1,"remaining":round(max(0,DURATION-elapsed(r)),2) if live else 0,"duration":DURATION}
    if key==r["key"]:
        data.update(auto=bool(r["accepted"]),players=[{"id":p["id"],"name":p["name"],"score":p["score"],"solved":p["id"] in r["solved"],"points":r["solved"].get(p["id"],0)} for p in r["players"].values()],feed=[dict(f,id=j) for j,f in enumerate(r["feed"])])
    elif key in r["players"]:
        p=r["players"][key]; data["me"]={"id":p["id"],"name":p["name"],"score":p["score"],"solved":p["id"] in r["solved"],"points":r["solved"].get(p["id"],0)}
    else: raise ValueError("Join the room first.")
    return data
def mutate(action,d):
    if action=="create": return new_room(d)
    r=room_for(d.get("code",""));r["touched"]=time.monotonic();refresh(r)
    if action=="join":
        name=str(d.get("name","")).strip()[:32]
        if not name: raise ValueError("Enter your display name.")
        if any(n["name"].casefold()==name.casefold() for n in r["players"].values()): raise ValueError("That name is already taken. Add your surname initial or choose a nickname.")
        if len(r["players"])>=150: raise ValueError("Room is full.")
        k=token();r["players"][k]={"id":len(r["players"])+1,"name":name,"score":0,"last":0}
        return {"key":k,"state":state(r,k)}
    key=d.get("key","")
    if action=="answer":
        p=r["players"].get(key)
        if not p: raise ValueError("Join the room first.")
        if r["phase"]!="live" or d.get("number")!=r["index"]+1: raise ValueError("This question is closed.")
        if p["id"] in r["solved"]: return {"status":"locked","points":r["solved"][p["id"]]}
        now=time.monotonic()
        if now-p["last"]<0.8: raise ValueError("Wait a moment before trying again.")
        a=str(d.get("answer","")).strip()[:120]
        if not a: raise ValueError("Enter an answer.")
        p["last"]=now
        # Check the deadline again using the exact scoring timestamp.
        seconds=now-r["start"]
        if seconds>=DURATION:
            refresh(r);raise ValueError("This question is closed.")
        ok=bool(r["accepted"]) and norm(a) in r["accepted"]
        f={"name":p["name"],"player":p["id"],"answer":a,"correct":False,"points":0,"potential":points_for(seconds),"time":round(seconds,2)}
        r["feed"].append(f)
        if ok: credit(r,f)
        return {"status":"correct" if ok else "wrong" if r["accepted"] else "received","points":f["points"]}
    if key!=r["key"]: raise ValueError("Host access required.")
    if action=="next":
        if r["phase"] not in ("lobby","reveal"): raise ValueError("Finish this question first.")
        accepted=parse_answers(d.get("answers",""))
        r.update(index=r["index"]+1,phase="live",start=time.monotonic(),closed=0,accepted=accepted,solved={},feed=[])
        for player in r["players"].values(): player["last"]=0
    elif action=="grade":
        if r["phase"]!="reveal": raise ValueError("End the question before grading.")
        if d.get("number")!=r["index"]+1: raise ValueError("This question has changed.")
        accepted=parse_answers(d.get("answers",""))
        if not accepted: raise ValueError("Enter at least one correct answer.")
        r["accepted"].update(accepted)
        for f in r["feed"]:
            if norm(f["answer"]) in accepted: credit(r,f)
    elif action=="close":
        if r["phase"]!="live": raise ValueError("No active question.")
        r.update(phase="reveal",closed=time.monotonic())
    elif action=="reset":
        if r["phase"]=="live": raise ValueError("End the question before resetting scores.")
        for p in r["players"].values(): p["score"]=0
        r["solved"]={};r["feed"]=[]
    elif action=="accept":
        if r["phase"] not in ("live","reveal"): raise ValueError("No active question.")
        if d.get("number")!=r["index"]+1: raise ValueError("This question has changed.")
        idx=d.get("feed")
        if type(idx) is not int or not 0<=idx<len(r["feed"]): raise ValueError("Submission not found.")
        credit(r,r["feed"][idx])
    else: raise ValueError("Unknown action.")
    return state(r,key)

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def reply(self,status,data,kind="application/json; charset=utf-8"):
        if isinstance(data,dict): data=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(status);self.send_header("Content-Type",kind);self.send_header("Content-Length",str(len(data)));self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff");self.send_header("Referrer-Policy","no-referrer");self.end_headers();self.wfile.write(data)
    def do_GET(self):
        u=urlparse(self.path)
        try:
            if u.path=="/api/state":
                q=parse_qs(u.query);code=q.get("code",[""])[0];key=self.headers.get("Authorization","").removeprefix("Bearer ")
                with LOCK: data=state(room_for(code),key)
                self.reply(200,data)
            elif u.path=="/health": self.reply(200,{"ok":True})
            elif u.path=="/": self.reply(200,(ROOT/"index.html").read_bytes(),"text/html; charset=utf-8")
            else: self.reply(404,{"error":"Not found"})
        except ValueError as e:self.reply(400,{"error":str(e)})
        except (BrokenPipeError,ConnectionResetError): pass
    def do_POST(self):
        try:
            if not self.path.startswith("/api/"): self.reply(404,{"error":"Not found"});return
            size=int(self.headers.get("Content-Length","0"))
            if not 0<size<=8192: raise ValueError("Invalid request size.")
            d=json.loads(self.rfile.read(size))
            if not isinstance(d,dict): raise ValueError("Invalid request.")
            with LOCK: result=mutate(self.path[5:],d)
            self.reply(200,result)
        except (ValueError,TypeError,KeyError) as e:self.reply(400,{"error":str(e)})
        except (BrokenPipeError,ConnectionResetError): pass

if __name__=="__main__":
    port=int(os.environ.get("PORT","8080"))
    print(f"Holiday Answer Showdown: http://localhost:{port}",flush=True)
    ThreadingHTTPServer(("0.0.0.0",port),Handler).serve_forever()

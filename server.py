"""Holiday Answer Showdown. Python 3.10+, standard library only."""
import json, os, secrets, time, threading, unicodedata, re, mimetypes
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

# Four distinct clues per puzzle; flags are rendered as graphics, not country letters.
QUESTIONS = [
 ("Celebrations","India",["✨","🎆","🪔","flag-in"],"Diwali",["deepavali","dipavali","festival of lights"], "A festival of lights celebrated by many communities in India and around the world with lamps, decorations and gatherings."),
 ("Celebrations","Brazil",["🥁","🎭","💃","flag-br"],"Rio Carnival",["carnival","carnaval","rio carnaval","brazilian carnival"], "A world-famous Brazilian celebration featuring samba music, elaborate costumes and colorful street parades."),
 ("Celebrations","USA",["🍂","🥧","🦃","flag-us"],"Thanksgiving",["thanksgiving day","turkey day"], "A U.S. holiday centered on gratitude, family gatherings and a traditional meal often featuring turkey."),
 ("Celebrations","India",["💦","🎨","🌈","flag-in"],"Holi",["festival of colors","festival of colours"], "A spring festival celebrated in India and elsewhere with colorful powders, music and water."),
 ("Food & treats","Brazil",["🍬","🍫","🥣","flag-br"],"Brigadeiro",["brigadeiros","brazilian chocolate truffle","chocolate truffle"], "A popular Brazilian sweet made with condensed milk, cocoa and butter, usually rolled in chocolate sprinkles."),
 ("Food & treats","USA",["🥣","🍎","🥧","flag-us"],"Apple pie",["american apple pie","apple pies"], "A classic dessert made with apples baked inside a pastry crust, often associated with American home cooking."),
 ("Food & treats","India",["🌶️","🥔","🔺","flag-in"],"Samosa",["samosas","aloo samosa"], "A savory, triangular pastry commonly filled with spiced potatoes, peas or other ingredients."),
 ("Food & treats","Brazil",["🧀","🍞","🥖","flag-br"],"Pão de queijo",["cheese bread","brazilian cheese bread","cheese rolls","pao de queijo"], "A popular Brazilian cheese bread made with tapioca starch, known for its chewy center and cheesy flavor."),
 ("Places & culture","USA",["🌆","🚕","🗽","flag-us"],"New York City",["new york","nyc","the big apple"], "An iconic American city known for its skyline, yellow taxis and the Statue of Liberty."),
 ("Places & culture","India",["🤍","🏛️","🕌","flag-in"],"Taj Mahal",["tajmahal","the taj mahal"], "A white-marble mausoleum in Agra, India, built by Mughal emperor Shah Jahan in memory of his wife Mumtaz Mahal."),
 ("Places & culture","Brazil",["🌴","⛰️","🕊️","flag-br"],"Christ the Redeemer",["christ redeemer","cristo redentor","christ the redeemer statue"], "The famous statue of Jesus overlooking Rio de Janeiro from the top of Corcovado mountain."),
 ("Places & culture","USA",["🏟️","🏈","🏆","flag-us"],"Super Bowl",["superbowl","the super bowl"], "The championship game of the National Football League, known for its halftime show and game-day celebrations."),
 ("Holiday finale","Global",["🦌","👃","🔴","🎅"],"Rudolph",["rudolph the red nosed reindeer","red nosed reindeer"], "Santa’s famous red-nosed reindeer, who guides his sleigh through fog in the beloved holiday story."),
 ("Holiday finale","Global",["🎀","🎁","🤫","🎅"],"Secret Santa",["secret santa exchange","secret santa gift exchange"], "A gift exchange where each person secretly gives a present to another participant."),
 ("Holiday finale","Global",["🎶","🛷","🔔","❄️"],"Jingle Bells",["jingle bell"], "A familiar holiday song about riding in a one-horse open sleigh and hearing its bells ring."),
]
ROOMS = {}
LOCK = threading.RLock()
DURATION = 30
STEP = 5
ROOT = Path(__file__).resolve().parent

def norm(s):
    s=unicodedata.normalize("NFKD",s.casefold())
    return " ".join(re.sub(r"[^a-z0-9 ]"," ", "".join(c for c in s if not unicodedata.combining(c))).split())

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
    r={"code":code,"key":token(),"players":{},"index":-1,"phase":"lobby","start":0,"closed":0,"manual":1,"solved":{},"feed":[],"touched":now}
    ROOMS[code]=r
    return {"code":code,"key":r["key"]}
def refresh(r):
    if r["phase"]=="live" and time.monotonic()-r["start"]>=DURATION:
        r["phase"]="reveal";r["closed"]=r["start"]+DURATION
def elapsed(r):
    if r["phase"]=="live": return max(0,time.monotonic()-r["start"])
    if r["phase"]=="reveal": return max(0,r["closed"]-r["start"])
    return 0
def state(r,key=""):
    refresh(r)
    i=r["index"]; q=QUESTIONS[i] if i>=0 else None
    live=r["phase"]=="live"; reveal=r["phase"]=="reveal"
    n=min(4,max(r["manual"],1+int(elapsed(r)//STEP))) if live else 4 if reveal else 0
    data={"code":r["code"],"phase":r["phase"],"number":i+1,"total":len(QUESTIONS),"remaining":round(max(0,DURATION-elapsed(r)),2) if live else 0,"duration":DURATION}
    if key==r["key"]:
        data.update(round=q[0] if q else "Lobby",clues=q[2][:n] if q else [],players=[{"id":p["id"],"name":p["name"],"score":p["score"],"solved":p["id"] in r["solved"],"points":r["solved"].get(p["id"],0)} for p in r["players"].values()],answer=q[3] if reveal else None,description=q[5] if reveal else None,feed=[dict(f,id=j) for j,f in enumerate(r["feed"])][-50:])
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
        if r["phase"]=="finished": raise ValueError("This game has finished.")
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
        q=QUESTIONS[r["index"]]; ok=norm(a) in {norm(x) for x in [q[3],*q[4]]}
        points=0
        if ok:
            points=max(100,round(1000-900*(now-r["start"])/DURATION))
            p["score"]+=points;r["solved"][p["id"]]=points
        r["feed"].append({"name":p["name"],"player":p["id"],"answer":a,"correct":ok,"points":points,"time":round(now-r["start"],1)})
        return {"status":"correct" if ok else "wrong","points":points}
    if key!=r["key"]: raise ValueError("Host access required.")
    if action=="next":
        if r["phase"] not in ("lobby","reveal"): raise ValueError("Finish this question first.")
        if r["index"]+1>=len(QUESTIONS): r["phase"]="finished"
        else:
            r.update(index=r["index"]+1,phase="live",start=time.monotonic(),closed=0,manual=1,solved={},feed=[])
            for player in r["players"].values(): player["last"]=0
    elif action=="clue":
        if r["phase"]!="live": raise ValueError("No active question.")
        r["manual"]=min(4,max(r["manual"],1+int(elapsed(r)//STEP))+1)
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
        f=r["feed"][idx];t=f["player"]
        if t not in r["solved"]:
            points=max(100,round(1000-900*f["time"]/DURATION));next(p for p in r["players"].values() if p["id"]==t)["score"]+=points;r["solved"][t]=points
            f.update(correct=True,points=points)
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

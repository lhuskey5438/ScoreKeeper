"""Holiday Showdown — Three Games. Python 3.10+, standard library only."""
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
# Built-in PowerPoint logo quiz, in the supplied answer-key order.
# Generic image filenames and opaque URLs avoid revealing the answers.
LOGOS = [
    ("Target", ["target corporation"]),
    ("Spotify", []),
    ("Audi", []),
    ("Puma", []),
    ("Airbnb", ["air bnb", "air b and b"]),
    ("Macy's", ["macys", "macy's department store"]),
    ("FedEx", ["fed ex", "federal express"]),
    ("Mastercard", ["master card"]),
    ("Cisco", ["cisco systems"]),
    ("Tata", ["tata group"]),
    ("New Balance", ["newbalance", "nb"]),
    ("Amul", []),
    ("HDFC Bank", ["hdfc", "h d f c", "h d f c bank"]),
    ("Northern Trust", ["northerntrust", "northern trust corporation"]),
    ("DHL", ["d h l", "dhl express"]),
]

def is_logo(r):
    return r["mode"]=="powerpoint" and r["ppt_kind"]=="logo"

# Source-pixel regions of the eight confirmed items. Converted to normalized
# coordinates so a click works at any browser size. Never send regions live.
def rectangle(left,top,right,bottom):
    return [(left,top),(right,top),(right,bottom),(left,bottom)]

FIND_PUZZLES = [
    ("Tiny Key", 596, 297, rectangle(227,191,252,204)),
    ("Butterfly", 663, 328, rectangle(477,166,504,188)),
    ("Starfish", 678, 339, rectangle(173,272,198,296)),
    ("Red Balloon", 672, 339, rectangle(578,129,594,149)),
    ("Tiny Spoon", 663, 334, rectangle(518,177,535,197)),
    ("Yellow Umbrella", 680, 341, rectangle(456,249,481,273)),
    ("Hidden Snake", 660, 327, [(148,225),(157,222),(167,226),(177,225),(182,215),(190,210),(201,209),(203,220),(192,223),(187,233),(178,239),(166,238),(156,242),(148,238)]),
    ("Birthday Candle", 676, 338, [(114,266),(129,253),(136,255),(138,263),(121,276),(114,274)]),
]

def find_region(index):
    _,w,h,poly=FIND_PUZZLES[index]
    return [[round(x/w,7),round(y/h,7)] for x,y in poly]

def point_inside(x,y,polygon):
    # Ray casting with edge inclusion.
    inside=False
    for i,(ax,ay) in enumerate(polygon):
        bx,by=polygon[(i+1)%len(polygon)]
        cross=(x-ax)*(by-ay)-(y-ay)*(bx-ax)
        if abs(cross)<1e-10 and min(ax,bx)-1e-9<=x<=max(ax,bx)+1e-9 and min(ay,by)-1e-9<=y<=max(ay,by)+1e-9:
            return True
        if (ay>y)!=(by>y) and x<(bx-ax)*(y-ay)/(by-ay)+ax:
            inside=not inside
    return inside

ROOMS = {}
LOCK = threading.RLock()
DURATION = 30
EMOJI_DURATION = 45
FIND_DURATION = 60
STEP = 6

def duration(r): return {"emoji": EMOJI_DURATION, "powerpoint": DURATION, "find": FIND_DURATION}[r["mode"]]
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
    r={"code":code,"key":token(),"players":{},"index":-1,"number":0,"mode":"emoji","ppt_kind":"logo","manual":1,"image_token":"","phase":"lobby","start":0,"closed":0,"accepted":set(),"solved":{},"feed":[],"touched":now}
    ROOMS[code]=r
    return {"code":code,"key":r["key"]}
def refresh(r):
    if r["phase"]=="live" and time.monotonic()-r["start"]>=duration(r):
        r["phase"]="reveal";r["closed"]=r["start"]+duration(r)
def elapsed(r):
    if r["phase"]=="live": return max(0,time.monotonic()-r["start"])
    if r["phase"]=="reveal": return max(0,r["closed"]-r["start"])
    return 0
def points_for(seconds, seconds_total=DURATION):
    return max(100,min(1000,round(1000-900*seconds/seconds_total)))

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
    data={"code":r["code"],"phase":r["phase"],"number":r["number"],"question":r["index"]+1,"mode":r["mode"],"remaining":round(max(0,duration(r)-elapsed(r)),2) if live else 0,"duration":duration(r)}
    if key!=r["key"] and key not in r["players"]: raise ValueError("Join the room first.")
    if r["mode"]=="emoji":
        i=r["index"];q=QUESTIONS[i] if i>=0 else None
        reveal=r["phase"]=="reveal"
        n=min(4,max(r["manual"],1+int(elapsed(r)//STEP))) if live else 4 if reveal else 0
        data.update(total=len(QUESTIONS),round=q[0] if q else "Lobby",clues=q[2][:n] if q else [],answer=q[3] if reveal else None,description=q[5] if reveal else None)
        data["players"]=[{"id":p["id"],"name":p["name"],"score":p["score"],"solved":p["id"] in r["solved"],"points":r["solved"].get(p["id"],0)} for p in r["players"].values()]
    if r["mode"]=="powerpoint":
        data["ppt_kind"]=r["ppt_kind"]
        if is_logo(r):
            data["total"]=len(LOGOS)
            if r["phase"] in ("live","reveal"):
                data["image"]=f'/logos/{r["code"]}/{r["image_token"]}.webp'
                if r["phase"]=="reveal": data["answer"]=LOGOS[r["index"]][0]
            if r["phase"] in ("reveal","finished"):
                data["players"]=[{"id":p["id"],"name":p["name"],"score":p["score"],"solved":p["id"] in r["solved"],"points":r["solved"].get(p["id"],0)} for p in r["players"].values()]
    if r["mode"]=="find":
        data["total"]=len(FIND_PUZZLES)
        if r["phase"] in ("live","reveal"):
            name,w,h,_=FIND_PUZZLES[r["index"]]
            data.update(target=name,image=f'/puzzles/{r["code"]}/{r["image_token"]}.webp',image_width=w,image_height=h)
            if r["phase"]=="reveal": data["region"]=find_region(r["index"])
        data["players"]=[{"id":p["id"],"name":p["name"],"score":p["score"],"solved":p["id"] in r["solved"],"points":r["solved"].get(p["id"],0)} for p in r["players"].values()]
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
    if action=="click":
        p=r["players"].get(key)
        if not p: raise ValueError("Join the room first.")
        if r["mode"]!="find" or r["phase"]!="live" or d.get("number")!=r["number"]:
            raise ValueError("This round is closed.")
        if p["id"] in r["solved"]: return {"status":"locked","points":r["solved"][p["id"]]}
        x,y=d.get("x"),d.get("y")
        if any(type(v) not in (float,int) or not 0<=v<=1 for v in (x,y)):
            raise ValueError("Click inside the picture.")
        now=time.monotonic()
        seconds=now-r["start"]
        if seconds>=duration(r):
            refresh(r);raise ValueError("This round is closed.")
        if now-p["last"]<1: raise ValueError("Wait one second before trying again.")
        p["last"]=now
        ok=point_inside(x,y,find_region(r["index"]))
        f={"name":p["name"],"player":p["id"],"answer":"Found item" if ok else "Missed item","correct":False,"points":0,"potential":points_for(seconds,duration(r)),"time":round(seconds,2)}
        r["feed"].append(f)
        if ok: credit(r,f)
        return {"status":"correct" if ok else "wrong","points":f["points"]}
    if action=="answer":
        if r["mode"]=="find": raise ValueError("Click the picture to answer.")
        p=r["players"].get(key)
        if not p: raise ValueError("Join the room first.")
        if r["phase"]!="live" or d.get("number")!=r["number"]: raise ValueError("This question is closed.")
        if p["id"] in r["solved"]: return {"status":"locked","points":r["solved"][p["id"]]}
        now=time.monotonic()
        if now-p["last"]<0.8: raise ValueError("Wait a moment before trying again.")
        a=str(d.get("answer","")).strip()[:120]
        if not a: raise ValueError("Enter an answer.")
        p["last"]=now
        # Check the deadline again using the exact scoring timestamp.
        seconds=now-r["start"]
        if seconds>=duration(r):
            refresh(r);raise ValueError("This question is closed.")
        ok=bool(r["accepted"]) and norm(a) in r["accepted"]
        f={"name":p["name"],"player":p["id"],"answer":a,"correct":False,"points":0,"potential":points_for(seconds,duration(r)),"time":round(seconds,2)}
        r["feed"].append(f)
        if ok: credit(r,f)
        return {"status":"correct" if ok else "wrong" if r["accepted"] else "received","points":f["points"]}
    if key!=r["key"]: raise ValueError("Host access required.")
    if action=="next":
        if r["phase"] not in ("lobby","reveal"): raise ValueError("Finish this question first.")
        if r["mode"]=="emoji":
            if r["index"]+1>=len(QUESTIONS):
                r["phase"]="finished"
                return state(r,key)
            q=QUESTIONS[r["index"]+1]
            accepted={norm(x) for x in [q[3],*q[4]]}
        elif r["mode"]=="find":
            if r["index"]+1>=len(FIND_PUZZLES):
                r["phase"]="finished"
                return state(r,key)
            accepted=set()
        elif is_logo(r):
            if r["index"]+1>=len(LOGOS):
                r["phase"]="finished"
                return state(r,key)
            name,aliases=LOGOS[r["index"]+1]
            accepted={norm(x) for x in [name,*aliases]}
        else:
            accepted=parse_answers(d.get("answers",""))
        r.update(index=r["index"]+1,number=r["number"]+1,phase="live",start=time.monotonic(),closed=0,manual=1,image_token=secrets.token_hex(12) if r["mode"]=="find" or is_logo(r) else "",accepted=accepted,solved={},feed=[])
        for player in r["players"].values(): player["last"]=0
    elif action=="switch":
        dest=d.get("mode","powerpoint")
        if dest not in ("powerpoint","find") or r["mode"]==dest or r["mode"]=="find" or (dest=="powerpoint" and r["mode"]!="emoji"):
            raise ValueError("This game mode is not available.")
        if r["phase"]=="live": raise ValueError("End the active question before switching.")
        ppt_kind=d.get("ppt_kind","logo")
        if ppt_kind not in ("logo","manual"): raise ValueError("Invalid PowerPoint mode.")
        r.update(mode=dest,ppt_kind=ppt_kind,index=-1,phase="lobby",start=0,closed=0,accepted=set(),manual=1,image_token="",solved={},feed=[])
        for player in r["players"].values(): player["last"]=0
    elif action=="ppt_kind":
        kind=d.get("kind")
        if r["mode"]!="powerpoint" or kind not in ("logo","manual"):
            raise ValueError("Invalid PowerPoint mode.")
        if r["phase"]=="live": raise ValueError("End the active round before switching.")
        if kind!=r["ppt_kind"]:
            r.update(ppt_kind=kind,index=-1,phase="lobby",start=0,closed=0,accepted=set(),image_token="",solved={},feed=[])
            for player in r["players"].values(): player["last"]=0
    elif action=="clue":
        if r["mode"]!="emoji" or r["phase"]!="live": raise ValueError("No active emoji question.")
        r["manual"]=min(4,max(r["manual"],1+int(elapsed(r)//STEP))+1)
    elif action=="grade":
        if r["mode"]!="powerpoint" or r["phase"]!="reveal": raise ValueError("End the PowerPoint round before grading.")
        if d.get("number")!=r["number"]: raise ValueError("This question has changed.")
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
        if r["mode"]=="find": raise ValueError("Find the Item is scored automatically.")
        if r["phase"] not in ("live","reveal"): raise ValueError("No active question.")
        if d.get("number")!=r["number"]: raise ValueError("This question has changed.")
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
            elif u.path.startswith(("/puzzles/","/logos/")):
                parts=u.path.split("/")
                if len(parts)!=4 or not re.fullmatch(r"[0-9a-f]{24}\.webp",parts[3]):
                    self.reply(404,{"error":"Not found"});return
                with LOCK:
                    r=room_for(parts[2]);refresh(r)
                    if not ((parts[1]=="puzzles" and r["mode"]=="find") or (parts[1]=="logos" and is_logo(r))) or r["phase"] not in ("live","reveal") or parts[3]!=r["image_token"]+".webp":
                        self.reply(404,{"error":"Image not available"});return
                    path=ROOT/parts[1]/f'{r["index"]+1}.webp'
                    data=path.read_bytes()
                self.reply(200,data,"image/webp")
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
    print(f"Holiday Showdown — Three Games: http://localhost:{port}",flush=True)
    ThreadingHTTPServer(("0.0.0.0",port),Handler).serve_forever()

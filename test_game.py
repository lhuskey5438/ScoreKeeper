import unittest
from unittest.mock import patch
import server as s

class GameTest(unittest.TestCase):
    def setUp(self):
        s.ROOMS.clear()
        self.clock=patch.object(s.time,"monotonic",return_value=1000)
        self.now=self.clock.start();self.addCleanup(self.clock.stop)
        r=s.new_room({});self.code=r["code"];self.key=r["key"]
        self.p=self.join("Alex");self.q=self.join("Morgan")
        self.host("switch",ppt_kind="manual")
    def join(self,name):
        return s.mutate("join",{"code":self.code,"name":name})["key"]
    def host(self,action,**kw):
        return s.mutate(action,{"code":self.code,"key":self.key,**kw})
    def answer(self,key,text,seconds,number=1):
        self.now.return_value=1000+seconds
        return s.mutate("answer",{"code":self.code,"key":key,"answer":text,"number":number})
    def test_automatic_scoring_and_aliases(self):
        self.host("next",answers="São Paulo | Sao Paolo")
        self.assertEqual(self.answer(self.p,"São Paulo",5)["points"],850)
        self.assertEqual(self.answer(self.p,"Sao Paolo",6)["status"],"locked")
        self.assertEqual(self.answer(self.q,"wrong",10)["status"],"wrong")
        self.assertEqual(self.answer(self.q,"sao paolo",15)["points"],550)
        self.assertEqual([p["score"] for p in self.host("close")["players"]],[850,550])
    def test_manual_only_and_original_time(self):
        self.host("next")
        self.assertEqual(self.answer(self.p,"blue",3)["status"],"received")
        self.answer(self.q,"Blue",10)
        self.answer(self.p,"red",15)
        self.now.return_value=1030
        result=self.host("grade",number=1,answers="BLUE")
        self.assertEqual([p["score"] for p in result["players"]],[910,700])
        self.assertEqual(self.host("grade",number=1,answers="blue")["players"],result["players"])
    def test_individual_manual_accept_and_earlier_correct(self):
        self.host("next",answers="Elephant")
        self.answer(self.p,"elefant",2)
        self.answer(self.p,"elephant",10)
        self.host("close")
        result=self.host("accept",number=1,feed=0)
        self.assertEqual(result["players"][0]["score"],940)
        self.assertEqual(self.host("accept",number=1,feed=0)["players"][0]["score"],940)
    def test_deadline_and_stale_round(self):
        self.host("next",answers="A")
        self.assertEqual(self.answer(self.p,"a",29)["points"],130)
        with self.assertRaises(ValueError):self.answer(self.q,"a",30)
        self.host("next",answers="B")
        with self.assertRaises(ValueError):self.answer(self.q,"a",31,number=1)
        self.assertEqual(self.answer(self.q,"B",31,number=2)["points"],970)
    def test_reset_and_authorization(self):
        self.host("next",answers="A")
        self.answer(self.p,"a",5)
        with self.assertRaises(ValueError):self.host("reset")
        self.host("close")
        for a in ("reset","grade","next","accept"):
            with self.assertRaises(ValueError):s.mutate(a,{"code":self.code,"key":self.p})
        result=self.host("reset")
        self.assertEqual(result["number"],1)
        self.assertEqual(len(result["players"]),2)
        self.assertTrue(all(p["score"]==0 for p in result["players"]))
        self.assertEqual(result["feed"],[])
    def test_unlimited_rounds_and_no_answer_leaks(self):
        for i in range(20):
            self.host("next",answers="Secret | Hidden")
            player=s.state(s.ROOMS[self.code],self.p)
            self.assertEqual(player["number"],i+1)
            self.assertNotIn("Secret",str(player))
            for field in ("accepted","answer","feed","players","clues","auto"):
                self.assertNotIn(field,player)
            self.host("close")
        self.assertEqual(s.state(s.ROOMS[self.code],self.key)["number"],20)
        with self.assertRaises(ValueError):s.state(s.ROOMS[self.code],"bad-token")
    def test_40_players(self):
        keys=[self.p,self.q]+[self.join(f"Player {i}") for i in range(38)]
        self.host("next",answers="Answer")
        for i,k in enumerate(keys):
            self.answer(k,"Answer",i/2)
        scores=s.state(s.ROOMS[self.code],self.key)["players"]
        self.assertEqual(len(scores),40)
        self.assertTrue(all(p["score"]>0 for p in scores))
    def test_international_answers(self):
        self.host("next",answers="नमस्ते | Olá")
        self.assertEqual(self.answer(self.p,"नमस्ते",5)["status"],"correct")
        self.assertEqual(self.answer(self.q,"ola",6)["status"],"correct")

class SharedRoomTest(unittest.TestCase):
    def test_full_emoji_game_then_powerpoint_same_room(self):
        s.ROOMS.clear()
        with patch.object(s.time,"monotonic",return_value=1000) as clock:
            room=s.new_room({});c,k=room["code"],room["key"]
            def host(action,**kw):return s.mutate(action,{"code":c,"key":k,**kw})
            player=s.mutate("join",{"code":c,"name":"Alex"})["key"]
            player2=s.mutate("join",{"code":c,"name":"Morgan"})["key"]
            def view(key=player):return s.state(s.ROOMS[c],key)
            self.assertEqual(view()["duration"],45)
            first=host("next")
            self.assertEqual(first["clues"],["✨"])
            self.assertEqual(first["mode"],"emoji")
            self.assertIsNone(view()["answer"])
            with self.assertRaises(ValueError):host("switch")
            with self.assertRaises(ValueError):s.mutate("switch",{"code":c,"key":player})
            clock.return_value=1006
            self.assertEqual(len(view()["clues"]),2)
            clock.return_value=1018
            self.assertEqual(len(view()["clues"]),4)
            ans=s.mutate("answer",{"code":c,"key":player,"answer":"Diwali","number":1})
            self.assertEqual(ans["points"],640)
            clock.return_value=1045
            self.assertEqual(view()["answer"],"Diwali")
            self.assertTrue(view()["description"])
            for i in range(2,16):
                host("next")
                clock.return_value+=45
                self.assertEqual(view()["phase"],"reveal")
            self.assertEqual(host("next")["phase"],"finished")
            switched=host("switch",ppt_kind="manual")
            self.assertEqual(switched["code"],c)
            self.assertEqual(switched["question"],0)
            self.assertEqual(switched["duration"],30)
            self.assertEqual(switched["mode"],"powerpoint")
            for p in (player,player2):
                data=view(p)
                self.assertEqual(data["phase"],"lobby")
                self.assertEqual(data["mode"],"powerpoint")
                self.assertNotIn("clues",data)
                self.assertNotIn("players",data)
            self.assertEqual(view()["me"]["score"],640)
            self.assertEqual(len(switched["players"]),2)
            start=host("next",answers="Earth")
            self.assertEqual(start["question"],1)
            self.assertEqual(start["number"],16)
            with self.assertRaises(ValueError):
                s.mutate("answer",{"code":c,"key":player,"answer":"Earth","number":15})
            clock.return_value+=5
            self.assertEqual(s.mutate("answer",{"code":c,"key":player,"answer":"Earth","number":16})["points"],850)
            self.assertEqual(view()["me"]["score"],1490)
            host("close");reset=host("reset")
            self.assertEqual([p["score"] for p in reset["players"]],[0,0])
            self.assertEqual(view()["me"]["score"],0)
            with self.assertRaises(ValueError):host("switch")



class FindItemTest(unittest.TestCase):
    def setUp(self):
        s.ROOMS.clear()
        self.clock=patch.object(s.time,"monotonic",return_value=1000)
        self.now=self.clock.start();self.addCleanup(self.clock.stop)
        r=s.new_room({});self.code=r["code"];self.key=r["key"]
        self.p=s.mutate("join",{"code":self.code,"name":"Alex"})["key"]
        self.q=s.mutate("join",{"code":self.code,"name":"Morgan"})["key"]
        self.host("switch",ppt_kind="manual")
        self.host("next",answers="Earth")
        self.now.return_value=1005
        s.mutate("answer",{"code":self.code,"key":self.p,"answer":"Earth","number":1})
        self.host("close")
        self.host("switch",mode="find")
    def host(self,action,**kw):
        return s.mutate(action,{"code":self.code,"key":self.key,**kw})
    def player(self,k=None):return s.state(s.ROOMS[self.code],k or self.p)
    def click(self,key,x,y,number):
        return s.mutate("click",{"code":self.code,"key":key,"x":x,"y":y,"number":number})
    def test_all_eight_and_same_room_scores(self):
        self.assertEqual(self.player()["mode"],"find")
        self.assertEqual(self.player()["me"]["score"],850)
        self.assertEqual(self.player()["duration"],60)
        self.assertNotIn("image",self.player())
        centers=[(240,198),(492,177),(186,285),(587,139),(527,184),(468,258),(173,230),(127,265)]
        for i,((x,y),(name,w,h,_)) in enumerate(zip(centers,s.FIND_PUZZLES)):
            start=self.host("next")
            self.assertEqual(start["target"],name)
            self.assertEqual(start["question"],i+1)
            self.assertEqual(self.player()["image"],start["image"])
            self.assertNotIn("region",start)
            self.assertNotIn("region",self.player())
            num=start["number"]
            self.now.return_value+=2
            self.assertEqual(self.click(self.p,0,0,num)["status"],"wrong")
            with self.assertRaises(ValueError):self.click(self.p,x/w,y/h,num)
            self.now.return_value+=3
            result=self.click(self.p,x/w,y/h,num)
            self.assertEqual(result,{"status":"correct","points":925})
            self.assertEqual(self.click(self.p,x/w,y/h,num)["status"],"locked")
            self.now.return_value+=5
            self.assertEqual(self.click(self.q,x/w,y/h,num)["points"],850)
            self.now.return_value+=49
            self.assertEqual(self.player()["phase"],"live")
            self.assertEqual(self.player()["remaining"],1)
            self.now.return_value+=1
            reveal=self.player()
            self.assertEqual(reveal["phase"],"reveal")
            self.assertTrue(s.point_inside(x/w,y/h,reveal["region"]))
            with self.assertRaises(ValueError):self.click(self.p,x/w,y/h,num)
        self.assertEqual(self.host("next")["phase"],"finished")
        self.assertEqual(self.player()["me"]["score"],850+8*925)
        self.assertEqual(self.player(self.q)["me"]["score"],8*850)
        self.assertNotIn("image",self.player())
        reset=self.host("reset")
        self.assertEqual([p["score"] for p in reset["players"]],[0,0])
    def test_click_auth_and_invalid_coordinates(self):
        self.host("next")
        num=self.player()["number"]
        for k,x,y,n in [(self.key,.4,.67,num),(self.p,-1,.5,num),(self.p,1.1,.5,num),(self.p,float("nan"),.5,num),(self.p,True,.5,num),(self.p,.4,.67,num-1)]:
            with self.assertRaises(ValueError):self.click(k,x,y,n)
        with self.assertRaises(ValueError):
            s.mutate("answer",{"code":self.code,"key":self.p,"answer":"Tiny Key","number":num})
        with self.assertRaises(ValueError):self.host("accept",number=num,feed=0)
        with self.assertRaises(ValueError):self.host("switch",mode="powerpoint")

class LogoTest(unittest.TestCase):
    def test_logo_quiz_and_transitions(self):
        s.ROOMS.clear()
        with patch.object(s.time,"monotonic",return_value=1000) as clock:
            room=s.new_room({});c,k=room["code"],room["key"]
            def host(action,**kw):return s.mutate(action,{"code":c,"key":k,**kw})
            p=s.mutate("join",{"code":c,"name":"Alex"})["key"]
            q=s.mutate("join",{"code":c,"name":"Morgan"})["key"]
            def view(key=p):return s.state(s.ROOMS[c],key)
            def answer(key,guess,num):return s.mutate("answer",{"code":c,"key":key,"answer":guess,"number":num})
            host("next")
            clock.return_value+=5
            initial=answer(p,"Diwali",1)["points"]
            host("close")
            lobby=host("switch")
            self.assertEqual(lobby["ppt_kind"],"logo")
            self.assertEqual(lobby["duration"],30)
            self.assertEqual(lobby["total"],15)
            self.assertEqual(view()["me"]["score"],initial)
            self.assertNotIn("image",view())
            names=["Target","Spotify","Audi","Puma","Airbnb","Macy's","FedEx","Mastercard","Cisco","Tata","New Balance","Amul","HDFC Bank","Northern Trust","DHL"]
            aliases={5:"Air BnB",6:"Macys",7:"Fed Ex",8:"Master Card",11:"NewBalance",13:"HDFC",15:"D H L"}
            images=set()
            for i,name in enumerate(names,1):
                start=host("next",answers="Ignore this manual key")
                self.assertEqual(start["question"],i)
                self.assertTrue(start["auto"])
                self.assertEqual(view()["image"],start["image"])
                self.assertTrue(start["image"].startswith(f"/logos/{c}/"))
                self.assertNotIn("answer",view())
                self.assertNotIn("answer",start)
                self.assertNotIn("accepted",view())
                self.assertNotIn("feed",view())
                self.assertNotIn(name.lower(),start["image"].lower())
                self.assertNotIn(start["image"],images)
                images.add(start["image"])
                self.assertTrue((s.ROOT/"logos"/f"{i}.webp").is_file())
                num=start["number"]
                with self.assertRaises(ValueError):host("ppt_kind",kind="manual")
                with self.assertRaises(ValueError):s.mutate("ppt_kind",{"code":c,"key":p,"kind":"manual"})
                clock.return_value+=1
                self.assertEqual(answer(p,"wrong answer",num)["status"],"wrong")
                clock.return_value+=4
                self.assertEqual(answer(p,aliases.get(i,name).upper(),num)["points"],850)
                self.assertEqual(answer(p,name,num)["status"],"locked")
                clock.return_value+=10
                self.assertEqual(answer(q,name,num)["points"],550)
                clock.return_value+=15
                self.assertEqual(view()["phase"],"reveal")
                self.assertEqual(view()["answer"],name)
                self.assertEqual(len(view()["players"]),2)
                with self.assertRaises(ValueError):answer(p,name,num)
            self.assertEqual(host("next")["phase"],"finished")
            self.assertEqual(view()["me"]["score"],initial+15*850)
            self.assertEqual(view(q)["me"]["score"],15*550)
            self.assertNotIn("image",view())
            manual=host("ppt_kind",kind="manual")
            self.assertEqual(manual["code"],c)
            self.assertEqual(manual["ppt_kind"],"manual")
            start=host("next",answers="Earth")
            clock.return_value+=5
            self.assertEqual(answer(p,"earth",start["number"])["points"],850)
            host("close")
            find=host("switch",mode="find")
            self.assertEqual(find["duration"],60)
            self.assertEqual(view()["me"]["score"],initial+16*850)
            self.assertEqual(len(find["players"]),2)

if __name__=="__main__":unittest.main()

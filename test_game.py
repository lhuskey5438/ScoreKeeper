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

if __name__=="__main__":unittest.main()

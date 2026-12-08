import unittest
from unittest.mock import patch
import server as s

class GameTest(unittest.TestCase):
    def test_full_game(self):
        r=s.new_room({})
        c,k=r["code"],r["key"]
        a=s.mutate("join",{"code":c,"name":"A"})["key"]
        b=s.mutate("join",{"code":c,"name":"B"})["key"]
        a2=s.mutate("join",{"code":c,"name":"C"})["key"]
        def host(action,**kw):return s.mutate(action,{"code":c,"key":k,**kw})
        def answer(key,guess,n=1):return s.mutate("answer",{"code":c,"key":key,"answer":guess,"number":n})
        self.assertEqual(host("next")["clues"],["✨"])
        self.assertNotIn("answer",s.state(s.ROOMS[c],a))
        self.assertEqual(answer(a,"wrong")["status"],"wrong")
        s.ROOMS[c]["players"][a]["last"]-=1
        self.assertEqual(answer(a,"Diwali")["status"],"correct")
        self.assertEqual(answer(a,"Diwali")["status"],"locked")
        self.assertEqual(answer(a2,"Diwali")["status"],"correct")
        s.ROOMS[c]["start"]-=5
        self.assertEqual(len(s.state(s.ROOMS[c],k)["clues"]),2)
        self.assertTrue(100<answer(b,"Deepavali")["points"]<s.ROOMS[c]["players"][a]["score"])
        self.assertIsNone(s.state(s.ROOMS[c],k)["answer"])
        self.assertNotIn("feed",s.state(s.ROOMS[c],a))
        self.assertEqual(host("close")["answer"],"Diwali")
        self.assertEqual(host("next")["number"],2)
        self.assertEqual(answer(a,"rio carnival",2)["status"],"correct")
        for i in range(2,16):
            s.ROOMS[c]["start"]-=s.DURATION+1
            self.assertEqual(s.state(s.ROOMS[c],k)["phase"],"reveal")
            host("next")
        self.assertEqual(s.ROOMS[c]["phase"],"finished")
        for q in s.QUESTIONS:self.assertEqual(len(q[2]),len(set(q[2])));self.assertEqual(len(q[2]),4)

    def test_30_second_timer_and_scoring(self):
        self.assertEqual(s.DURATION,30)
        self.assertEqual(s.STEP,5)
        with patch.object(s.time,"monotonic",return_value=1000) as clock:
            r=s.new_room({});c,k=r["code"],r["key"]
            players=[s.mutate("join",{"code":c,"name":f"Player {i}"})["key"] for i in range(7)]
            s.mutate("next",{"code":c,"key":k})
            for i,(seconds,clues,points) in enumerate([(0,1,1000),(5,2,850),(10,3,700),(15,4,550),(20,4,400),(29,4,130)]):
                clock.return_value=1000+seconds
                state=s.state(s.ROOMS[c],k)
                self.assertEqual(state["phase"],"live")
                self.assertEqual(len(state["clues"]),clues)
                self.assertEqual(state["remaining"],30-seconds)
                result=s.mutate("answer",{"code":c,"key":players[i],"answer":"Diwali","number":1})
                self.assertEqual(result["points"],points)
            clock.return_value=1030
            self.assertEqual(s.state(s.ROOMS[c],k)["phase"],"reveal")
            with self.assertRaises(ValueError):
                s.mutate("answer",{"code":c,"key":players[6],"answer":"Diwali","number":1})

    def test_descriptions_revealed_only_when_closed(self):
        r=s.new_room({}); c,k=r["code"],r["key"]
        player=s.mutate("join",{"code":c,"name":"Test player"})["key"]
        self.assertIsNone(s.state(s.ROOMS[c],k)["description"])
        for index,question in enumerate(s.QUESTIONS):
            self.assertTrue(question[5])
            s.mutate("next",{"code":c,"key":k})
            for viewer in (k,):
                self.assertIsNone(s.state(s.ROOMS[c],viewer)["description"])
            if index%2:
                s.ROOMS[c]["start"]-=s.DURATION+1
            else:
                s.mutate("close",{"code":c,"key":k})
            for viewer in (k,):
                data=s.state(s.ROOMS[c],viewer)
                self.assertEqual(data["description"],question[5])
                self.assertEqual(data["answer"],question[3])
        s.mutate("next",{"code":c,"key":k})
        self.assertIsNone(s.state(s.ROOMS[c],k)["description"])

    def test_individual_leaderboard(self):
        r=s.new_room({}); c,k=r["code"],r["key"]
        keys=[s.mutate("join",{"code":c,"name":f"Player {i+1}"})["key"] for i in range(40)]
        with self.assertRaises(ValueError): s.mutate("join",{"code":c,"name":"player 1"})
        s.mutate("next",{"code":c,"key":k})
        for key in keys:
            self.assertEqual(s.mutate("answer",{"code":c,"key":key,"answer":"Diwali","number":1})["status"],"correct")
        state=s.state(s.ROOMS[c],k)
        self.assertEqual(len(state["players"]),40)
        self.assertTrue(all(p["solved"] and p["score"]>0 for p in state["players"]))
        self.assertFalse(any(key in str(state) for key in keys))
        self.assertNotIn("teams",state)

    def test_manual_accept_and_authorization(self):
        r=s.new_room({}); c,k=r["code"],r["key"]
        p=s.mutate("join",{"code":c,"name":"Player"})["key"]
        with self.assertRaises(ValueError):s.mutate("next",{"code":c,"key":p})
        s.mutate("next",{"code":c,"key":k})
        s.mutate("answer",{"code":c,"key":p,"answer":"diwli","number":1})
        state=s.mutate("accept",{"code":c,"key":k,"feed":0,"number":1})
        self.assertTrue(state["players"][0]["solved"])
        self.assertTrue(state["feed"][0]["correct"])
        s.mutate("close",{"code":c,"key":k})
        with self.assertRaises(ValueError):s.mutate("answer",{"code":c,"key":p,"answer":"Diwali","number":1})
    def test_player_view_is_private_and_minimal(self):
        r=s.new_room({}); c,k=r["code"],r["key"]
        p=s.mutate("join",{"code":c,"name":"Player"})["key"]
        s.mutate("next",{"code":c,"key":k})
        for phase in ("live","reveal"):
            data=s.state(s.ROOMS[c],p)
            self.assertEqual(data["phase"],phase)
            self.assertIn("remaining",data)
            for field in ("answer","description","clues","feed","players","round"):
                self.assertNotIn(field,data)
            if phase=="live": s.mutate("close",{"code":c,"key":k})
        with self.assertRaises(ValueError): s.state(s.ROOMS[c],"bad-key")

    def test_reset_scores(self):
        r=s.new_room({}); c,k=r["code"],r["key"]
        p=s.mutate("join",{"code":c,"name":"Player"})["key"]
        q=s.mutate("join",{"code":c,"name":"Other"})["key"]
        s.mutate("next",{"code":c,"key":k})
        for player in (p,q):
            s.mutate("answer",{"code":c,"key":player,"answer":"Diwali","number":1})
        with self.assertRaises(ValueError): s.mutate("reset",{"code":c,"key":k})
        s.mutate("close",{"code":c,"key":k})
        with self.assertRaises(ValueError): s.mutate("reset",{"code":c,"key":p})
        result=s.mutate("reset",{"code":c,"key":k})
        self.assertEqual(result["number"],1)
        self.assertEqual(result["phase"],"reveal")
        self.assertEqual(len(result["players"]),2)
        self.assertTrue(all(x["score"]==0 for x in result["players"]))
        self.assertEqual(result["feed"],[])
        s.mutate("next",{"code":c,"key":k})
        self.assertGreater(s.mutate("answer",{"code":c,"key":p,"answer":"Carnival","number":2})["points"],0)

if __name__=="__main__":unittest.main()

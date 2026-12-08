HOLIDAY ANSWER SHOWDOWN — POWERPOINT COMPANION
================================================
A universal answer collection and scoring app for live games in Teams.
No built-in questions, clues or PowerPoint upload required.

HOST
1. Create a room. Send its join link to the Teams chat once.
2. Have the presenter share ONLY their PowerPoint window. Keep your
   scoring website private (it displays answer keys and submitted guesses).
3. Optionally type the correct answer(s) before starting a question.
   Separate spelling variants with | (e.g. New York City | NYC).
   Leave blank to collect answers and grade manually afterward.
4. As the presenter shows the slide, click Start 30-second round.
   Each correct answer earns up to 1,000 points based on arrival time.
5. After the round closes automatically or you click End round,
   enter correct/alternate answers and click Grade matching answers.
   You can also accept individual submissions manually.
6. Check the leaderboard. Start the next round whenever ready.
   There is no fixed number of rounds or built-in question list.
7. Reset scores between games (all players remain in the room).
   Reset scores is disabled during an active round.

PLAYERS
Open the shared link, enter your display name and join. Watch the Teams
PowerPoint and type answers in the website while the 30-second timer runs.
With automatic grading, wrong guesses can be retried and a correct answer
locks the round. With manual grading, submissions are recorded for review.
Only the best correct submission per person earns points in each round.
If a host approves an earlier correct spelling, its original time counts.

SCORING
1,000 points at start; decreases 30 points/second; round closes at 30s.
Examples: 5s=850, 10s=700, 15s=550, 20s=400, 25s=250, 29s=130.
Manual grading uses the timestamp when the answer arrived, not grading time.

DEPLOY ON RENDER
Extract the ZIP into the existing Holiday Answer Showdown GitHub repo,
replacing same-named files. Keep Dockerfile, server.py, index.html and
render.yaml in the repository root. Commit and redeploy the web service.
Alternatively use a new repository/service to keep the previous version.
Docker runtime; one server instance. The /health route is provided.
Open the deployed HTTPS URL to host. Players use the room invite URL.
Use the approved work network/hosting arrangement. Test before the event.
Server memory holds scores, names and answers; restart/cold-start loses
the room. No analytics or third-party scripts. Use display names only.

LOCAL TEST
Windows: START-WINDOWS.bat (requires Python 3.10+).
Other systems: python3 server.py; open http://localhost:8080.
Localhost is not accessible to remote colleagues.
Run python -m unittest -v for automated tests.

HOLIDAY ANSWER SHOWDOWN — SIMPLE PLAYER EDITION
================================================
A separate, Render-ready version of the Holiday Emoji Showdown.

15 questions, approximately 10–15 minutes including discussion and join time.
Players compete individually. No login or installation required.

PLAYERS
1. Enter the six-character room code and a unique display name.
   An invite link pre-fills the room code.
2. After joining, the only game controls are the countdown and answer box.
   Submit guesses with Enter or the Submit button.
3. Read the clue on the host's shared Teams screen. Players see a short
   correct/incorrect status; one correct answer per round earns points.
4. Wait for the host to start the next question.

HOST
1. Open the website, click Host a game, then Create room.
2. Copy the join link into Teams chat. Share your host browser window in Teams.
3. Start a question. The host sees emoji clues at 0, 5, 10 and 15 seconds.
   The 30-second timer gives players 15 seconds after the final clue.
4. The answer and short explanation appear when time expires or you click
   End question. The host has the live individual leaderboard.
5. Keep the collapsed Answer feed closed while sharing, as it contains
   actual player guesses. Open it privately to accept alternate answers.
6. Reset scores clears everyone's points and the previous round's submissions
   without removing players or changing question progress. This is available
   only between questions (or in the lobby or after the game).
7. Start the next question when ready. Allow ~10 seconds to discuss each
   answer; all 15 questions plus discussion take about 10 minutes.
8. After question 15, click Show final winners.

SCORING
A correct answer earns 100–1,000 points, based on time received by the server.
Points decrease by 30 per second. Wrong guesses earn zero; retry is allowed.
Time      Points
 0s       1000
 5s        850
10s        700
15s        550
20s        400
25s        250
29s        130
30s        round closes

TRY LOCALLY
Extract the ZIP. On Windows run START-WINDOWS.bat (Python 3.10+ required).
On macOS/Linux run python3 server.py. Open http://localhost:8080.
Create a host room and open the join link in a separate browser tab.
Localhost is not accessible to remote colleagues.

DEPLOY A SEPARATE WEBSITE ON RENDER
1. Extract the ZIP and upload its contents to a new GitHub repository.
   Dockerfile, server.py, index.html and render.yaml must be at the root.
2. In Render, create a new Web Service connected to the new repository.
   Choose Docker runtime and Free instance type (if desired).
3. Deploy. Render supplies the new HTTPS website URL.
4. Open that URL and create a room. Share the generated join link in Teams.
   Your existing Emoji Showdown site/repository remains unchanged.

Single instance hosting required. Rooms and scores are stored in server
memory; a restart ends the game. Free hosting may sleep when idle. Start
and test the website before the party; check access from your work network
and colleagues' networks. No analytics or third-party scripts. Use display
names or nicknames only. Room codes are not strong authentication.

TESTS
Run python -m unittest -v in the extracted folder.

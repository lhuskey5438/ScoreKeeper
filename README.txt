HOLIDAY SHOWDOWN — THREE GAMES
==================================
One room, one link, three game modes. Up to 150 individual players.

1. Open the website, click Host a game, create a room.
2. Share the invite link in Teams chat. Players enter a display name and join.
3. Start Emoji Showdown. The original 15 emoji puzzles display on host and
   player screens. Four clues appear at 0, 6, 12 and 18 seconds; each round
   lasts 45 seconds. Answers and short explanations appear at the end.
   Correct answers earn 100–1,000 points, based on original submission time.
   Host can accept valid spelling alternatives manually.
4. After question 15, click Show final winners. The host can then click
   Switch to PowerPoint games. You can also switch earlier between questions.
   Confirm the switch; all players remain connected under the same room code.
5. In PowerPoint mode, have a coworker share only their slide window in Teams.
   The player browser now displays just the timer, answer box and feedback.
   The host enters an optional correct answer key, or leaves it empty to
   manually grade submitted answers afterward. Separate alternate answers
   with | (e.g. New York City | NYC).
6. Click Start 30-second round as a slide appears. Correct answers earn up
   to 1,000 points, decreasing by 30 points each second. Grade matching
   answers after a round, or accept individual submissions. Manual scoring
   uses original arrival time, not grading time.
7. Click Switch to Find the Item when you finish the PowerPoint games.
   The host can also switch straight from Emoji Showdown if needed.
   The eight rounds follow the confirmed order: Tiny Key, Butterfly, Starfish,
   Red Balloon, Tiny Spoon, Yellow Umbrella, Hidden Snake, Birthday Candle.
   Each picture has 60 seconds. Players click/tap the item directly.
   Correct clicks lock in 100–1,000 points based on server receipt time.
   Available points decrease by 15 per second over the minute.
   Wrong clicks earn zero and trigger a one-second retry cooldown.
   After the round closes, the correct location is outlined in yellow.
   Click Start next picture; after round 8, click Show final winners.
8. Scores carry over when switching. Click Reset scores between games if
   you want to start the leaderboard from zero. Players stay connected.

DEPLOYMENT
This replaces the original Holiday Emoji Showdown files, not the separate
PowerPoint-only site. Extract the ZIP and upload the included files to the
same GitHub repository used by your original Render web service, replacing
matching files. Commit and redeploy. Dockerfile, server.py, index.html and
render.yaml must remain at repository root. Include the entire puzzles/
folder with its eight WebP images. The Dockerfile copies these into the app.
The existing URL stays the same.
Deploy BEFORE your party; restarting the server loses active rooms/scores.
Single server instance; /health route provided. Test the deployed URL before
the event, including access from coworkers' networks.

LOCAL PRACTICE
Windows: START-WINDOWS.bat (requires Python 3.10+).
macOS/Linux: python3 server.py. Open http://localhost:8080.
Use separate tabs/devices for host and players. Localhost is not available
to remote colleagues. Run python -m unittest -v for automated tests.

PRIVACY
Keep the host dashboard private since it contains submitted answers.
Display names, guesses and scores live in server memory only. Use nicknames;
share room codes only with intended participants. No third-party scripts. Image links are released per active round; correct
coordinates are validated on the server and revealed only at round end.

FROM python:3.12-slim
WORKDIR /app
COPY server.py index.html ./
COPY puzzles ./puzzles
COPY logos ./logos
ENV PORT=8080
EXPOSE 8080
CMD ["python", "server.py"]

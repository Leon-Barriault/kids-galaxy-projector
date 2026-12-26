# Trial: a more realistic wall

This branch is a study for the intent `261226-realistic-look`. It is not meant to
be merged: the checks that describe the old sky do not pass here.

Try it next to your normal folder, so nothing of yours changes:

```bash
git fetch origin
git worktree add ../kids-galaxy-look origin/experiment/realistic-wall
cd ../kids-galaxy-look
docker compose up --build -d
```

Open <http://127.0.0.1:8000/?rate> full screen on the projector, then send twelve
sample drawings:

```bash
docker compose exec pi-server python /app/static/experiment/sample_planets.py
```

The box at the top right shows how steady the picture is. The goal is "95 of 100
within 16.7 ms" (a 60 Hz projector shows 16.7). Write the number down with all
twelve planets on the wall.

The drawings look best with "Planet look: Like the drawing".

When you are done:

```bash
docker compose down
cd ../kids-galaxy-projector
git worktree remove --force ../kids-galaxy-look
```

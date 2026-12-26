# Stories

Intent: 261226-realistic-look

## Story 1: I can always find my planet

As a child
I can see my planet from the back of the room at any moment
so that I can show it to someone.

### Acceptance criteria

1. With 12 planets on a 16:9 wall, every planet stays on the screen for its
   whole turn.
2. At 1920 × 1080, every planet is at least 75 pixels across at all times.
3. No two planets, rings included, ever touch.
4. A planet keeps its place when the wall reloads or another planet leaves.

### English and French copy

- None

## Story 2: my drawing looks painted, not printed

As a child
I can recognise every line I drew in a close view
so that I am proud of it.

### Acceptance criteria

1. In a view where the planet fills two thirds of the wall height, stroke edges
   are smooth in both planet looks.
2. The colours on the planet match the colours of the drawing within the limit
   the colour checks use today.
3. The print card and the STL of a stored planet do not change.

### English and French copy

- None

## Story 3: my planet gets its moment

As a child
I can see the wall welcome my planet when I launch it
so that the launch feels real.

### Acceptance criteria

1. When a planet arrives, the camera travels to it, the lines appear in the
   order they were drawn, and the camera returns to the wide view.
2. Three planets that arrive together are welcomed one after the other. More
   than three do not make a queue that lasts longer than a minute.
3. When nothing arrives, each planet is visited in turn.
4. The drawn side faces the camera during a visit.
5. With reduced motion, the camera does not travel. With "Clean wall", no words
   appear.
6. The manager can turn the visits off.
7. A click on the wall does not end a visit. Whoever really turns the view has it for
   a minute, but a new planet is still welcomed.
8. The words about the newest planet leave after a time the manager chooses. It is
   30 seconds to begin with.

Léon asked for 7 and 8 on 2026-12-26 after he tried the wall.

### English and French copy

- Wall: "Newest planet" / « La dernière planète », "Now visiting" /
  « En visite chez »
- Manager: "Visit each planet" / « Visiter chaque planète », with one line of
  help in each language
- Manager: "Name of the newest planet" / « Nom de la dernière planète », with
  "10 s", "30 s", "1 min", "5 min" and "Always" / « Toujours »
- Guides: `daily` in both languages, for the new switch and the new choice

## Story 4: a sky worth looking at

As a visitor
I can enjoy the wall even before the first drawing
so that the room feels special.

### Acceptance criteria

1. The sun has a moving surface and a soft edge. The sky shows a Milky Way and
   stars of different size and colour. No particle is a square.
2. Every theme keeps its own colours. Night sky and Remembrance Day stay quiet.
3. On the room computer at the projector's resolution, 95 of 100 pictures are
   ready within 16.7 ms with 12 planets, 3 of them ringed.
4. The wall runs for 8 hours without growing memory use.

### English and French copy

- None

## Story 5: a tablet that looks like the wall

As a child
I can pick a shape and friends from pictures of the real things
so that I know what I will get.

### Acceptance criteria

1. No emoji is used as a picture. Shapes and friends are pictures made by the
   wall's engine and stored in the app.
2. Every control keeps a touch target of at least 48 dp, and text keeps the
   contrast the theme test checks.
3. The three steps, the grown-up check and the errors work as they do today.
4. At launch the planet leaves the top of the tablet and the message points to
   the wall.

### English and French copy

- "Look at the wall!" / « Regarde le mur! » replaces the launched message
- All other texts stay

## Story 6: tools that are calm and clear

As the manager
I can see the room and the planets at a glance
so that I can help the children instead of reading a list.

### Acceptance criteria

1. Planets are shown as pictures. Remove, print and STL work as they do today.
2. Themes are shown as pictures of the sky.
3. "Before you leave" says what it does before it does it.
4. The setup page uses the same colours, type and words.

### English and French copy

- "Erase the names" / « Effacer les noms » with one line that explains it

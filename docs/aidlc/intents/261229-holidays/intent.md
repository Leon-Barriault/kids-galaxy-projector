# Intent: holidays that dress the wall, and leave the planets the stars

- Date: 2026-12-29
- Profile: feature
- Author: Dev Team, from Léon's request

## Problem

Léon asked to expand the holiday functions, to check what a bot had started, and to make
the themes better. The review of the wall on 2026-12-29 found:

- **The decorations hung in the sky, and the view drifts.** The view goes round the sun
  once in twenty minutes. After ten minutes the eggs, rabbits and pumpkins of the back
  hung in front of the planets and behind the names.
- **They were simple shapes.** A bunch of small balls stood for a rabbit.
- **Holidays come when the room is closed.** Easter showed from Good Friday to Easter
  Monday, the Fête nationale on June 23 and 24. Most children never saw them.
- **The manager cannot see what comes.** The page says which theme is on now, and nothing
  about the next one.
- **There is no sky for one day.** For a birthday the manager has to switch to manual, and
  has to think of switching back.
- **Nobody asks for the province**, although it decides about two holidays. Every room
  begins with Québec.

The proposed wall is [at the end of this page](#screens).

## Users

Children, the adults with them, and the manager.

## Outcome

On a holiday the wall is a feast at first sight, and the planets stay the stars. The
children see it on days when the room is open. The manager knows what comes next, and can
give one child the sky for one day.

## In scope

- Wall: twelve holidays, three of them new: Valentine's Day, St. Patrick's Day, Birthday.
- Wall: the name of the holiday, and a click that brings the little moon back.
- Calendar: longer holidays, a rule for two at the same time, the dates in the answer of
  the room.
- Manager page and manager tablet: dates, what comes next, "Today only", a few words.
- Setup wizard: the province.

## Out of scope

- Sound.
- Holidays that a room invents, with a date of their own.
- Stamps and colours for the holiday on the children's tablets.

## Constraints

- Local network only. Every shape is made by the wall itself: no picture and no model
  comes from outside.
- The kids' planets pass in front of everything. The corner with the words stays free.
- Remembrance Day stays quiet: no visitor, no fireworks, no burst.
- Fireworks are slow and silent, and never flash.
- "Ambient theme effects" switches the scenery off. "Clean wall" hides all words.
- The wall keeps a steady picture on the room computer.
- English and French change together. Touch targets stay at least 48 dp.
- A room that saved its settings before keeps them, and gets the new holidays.

## Questions for Léon

1. **The dates.** They are in [stories.md](stories.md), story 2.
2. **A first name on the wall.** The words of "Today only" may hold one. They are for one
   day, and the room forgets them after midnight.

## Specialist notes

### Product and UX

- The first pictures showed the little moon all day. Léon at 17:34: "the little moon in the
  corner might be a bit too much", "maybe just during the first loading". At 17:38: "maybe
  popup also that moon when clicking on the text for the text of the holiday". So the moon
  greets for half a minute, and the name of the holiday stands beside "Kids Galaxy". A
  click on it brings the moon back.
- Without the moon the sky has to tell which holiday it is. Every holiday therefore has
  its own colours, its own weather, and a visitor now and then.
- St. Patrick's Day, Léon at 18:22: "one for st-patrick's day would be great for the
  holiday. with the cloves, leprecaun instead of the astronaut, green hue".

### Security

- No new route. The words are plain text, 40 characters at most, and never logged.
- "Erase the names" removes the words too.

### Architecture and code quality

- The bot's decorations are replaced, not kept beside the new ones.
- A scene is one shape with one material. It costs between 2 and 9 draws and at most
  160 thousand triangles. `check_holiday_scenes.mjs` measures this without a graphics card,
  together with the promises to the planets and to the words.

## Screens

| The wall opens | Half a minute later |
|---|---|
| ![The wall at Christmas: a snowy little moon with a cabin and a snowman, northern lights and Santa's sleigh](screens/greeting.jpg) | ![The same sky without the little moon. The word Christmas stands beside Kids Galaxy](screens/afterwards.jpg) |

| All twelve little moons |
|---|
| ![Twelve pictures of the wall, one for each holiday](screens/twelve-holidays.jpg) |

| The manager page shows when each holiday comes | "Today only" for a birthday |
|---|---|
| ![The Sky tab of the manager page: a picture and the dates of every holiday, and a sentence that says what is on the wall now and what comes next](screens/calendar.jpg) | ![The same tab with Today only: a field with the words Happy birthday, Léa! and the card Birthday in a golden frame](screens/today-only.jpg) |

| The wall on that day |
|---|
| ![The wall with the words Happy birthday, Léa! in large letters, a cake, balloons and presents on the little moon](screens/birthday.jpg) |

| The friends of a planet on five holidays, and on every other day |
|---|
| ![Six pictures of a planet from close by. Beside it fly Cupid and a heart with wings, a leprechaun and a pot of gold, a rabbit on a carrot and a painted egg, a little witch and a pumpkin, Santa and a gift, an astronaut and a satellite](screens/friends.jpg) |

| The three astronauts |
|---|
| ![An astronaut in a white suit with red stripes waves, one with blue stripes drifts, and one in orange flies with an arm stretched out](screens/astronauts.jpg) |

| The same friends on the printed card |
|---|
| ![Six printed cards. On each one a friend is above the planet on the right, and the other one below it on the left](screens/cards.jpg) |

# Intent: a wall and tablets as beautiful as the drawings

- Date: 2026-12-26
- Profile: feature
- Author: Dev Team, from Léon's request

## Problem

Léon asked for every app to be more attractive, more stunning and more
realistic. Looking at the wall as it is today shows more than a matter of taste:

- **Planets are small.** On a 1080p wall a planet is about 24 to 43 pixels
  across on average.
- **Planets leave the wall.** With a full gallery, the four outer planets are
  off the wall for 37 to 53 % of each turn. The outermost one needs 30 minutes
  for a turn in calm mode, so a child can wait 15 minutes to see it again.
- **Outer planets are nearly dark.** Sunlight on the outermost orbit is about
  fifty times weaker than on the innermost one.
- **Brush strokes look ragged** in a closer view. The relief changes faster
  than the body has points to follow it.
- **The sky is flat.** The sun is a disc with visible rings, the holiday
  particles are squares, and the stars are all alike.
- **The fonts the pages ask for are not in the box**, so each computer shows a
  different one.
- **The tablets use emoji for planets and friends.** They change from one
  tablet to the next and do not look like what appears on the wall.

The proposed screens were drawn for Léon on a design canvas on 2026-12-26.

## Users

Children who draw, the adults with them, and the manager tablet operator.

## Outcome

A child sees the drawing large, whole and well lit, finds it again at any
moment, and gets a moment of their own when it arrives. The tablets, the wall
and the setup page look like one product.

## In scope

- Wall: orbits, camera, light, sun, sky, rings, moon, satellite, air, words.
- Wall: the camera visits a planet when it arrives, then each planet in turn.
- Kid tablet, manager tablet and setup page: colours, type, pictures, layout.
- One rounded font for titles and one for text, shipped with the apps (both
  under the SIL Open Font License).

## Out of scope

- The drawing data, the stored files and the exports. The printed card and the
  STL keep the look approved today.
- Sound.
- New planet shapes, friends or themes.

## Constraints

- Local network only. Every picture and font is served by the room.
- The drawing stays recognisable and its colours stay the ones the child chose.
- Calm mode and reduced motion are respected: with reduced motion the camera
  does not travel.
- Words follow "Clean wall": no name is shown when the wall is clean.
- Touch targets stay at least 48 dp. English and French change together.
- The wall keeps a steady picture on the room computer. This must be measured
  there: the development workspace has no graphics card.
- `galaxy.js` stays the composition root and the render stages keep their order.

## Open questions for Léon

1. **Camera visits.** On by default, with a switch on the manager tablet?
   Proposed: yes.
2. **Planet look.** "Classic" is the default and turns a face or a heart into
   bands. Make "Like the drawing" the default for new rooms? Proposed: yes.
   Rooms that already chose keep their choice.
3. **Names during a visit.** Show the planet name while the camera is close?
   Proposed: yes, unless "Clean wall" is on.

## Specialist notes

### Product and UX

- Three shared orbits replace twelve. No two ringed planets can touch: the
  4.5 clearance between orbits is kept, and planets that share an orbit are at
  least 9 apart.
- One sentence at a time on the wall. The caption sits low on the left.
- Real pictures of the shapes and friends come from the wall's own 3D engine,
  so what a child picks is what the wall shows.

### Security

- No new route and no new permission. Fonts and pictures are static files.

### Architecture and code quality

- A working prototype is on `experiment/realistic-wall`. It is a study, not a
  merge candidate: it has no tests of its own, and checks that describe the old
  sky (`check_orbit_lanes.mjs` among them) must be rewritten first.
- All twelve planets are now on the screen together, so they are the largest
  cost, not the light effects. In a software renderer at 1080p one picture takes
  0.40 s today and 1.03 s in the prototype (1.68 s before the wide view got a
  lighter mesh). This says where to look. It does not predict the room computer,
  so B1 measures there first.

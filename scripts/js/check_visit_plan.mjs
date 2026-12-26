/**
 * Whose turn it is to be visited by the camera.
 *
 * Story 3 of the wall's new look, without a camera: a new planet is welcomed at
 * once, several are welcomed one after the other, the line never lasts longer
 * than a minute, and every planet has its turn when nobody arrives.
 */
import { MOST_WAITING, REST_SECONDS, VisitPlan } from './VisitPlan.js';

let failures = 0;
const check = (name, ok, detail = '') => {
  if (!ok) failures += 1;
  console.log(`  ${ok ? 'ok  ' : 'FAIL'} ${name}${detail ? ` (${detail})` : ''}`);
};

const STEP = 1 / 30;

/** A wall with a clock that only moves when the check says so. */
function wallWith(ids) {
  const diary = [];
  const wall = {
    seconds: 0,
    diary,
    allowed: true,
    touring: true,
    present: new Set(ids),
    unfinished: new Set(),
  };
  const note = (what) => (visit) => diary.push({ what, id: visit.id, kind: visit.kind, at: wall.seconds });
  wall.plan = new VisitPlan({
    onStart: note('start'),
    onNear: note('near'),
    onLeave: note('leave'),
    onEnd: note('end'),
    onMissed: (id) => diary.push({ what: 'missed', id, at: wall.seconds }),
  });
  wall.run = (seconds) => {
    for (const until = wall.seconds + seconds; wall.seconds < until; ) {
      wall.seconds += STEP;
      wall.plan.advance(STEP, {
        allowed: wall.allowed,
        touring: wall.touring,
        present: wall.present,
        isReady: (id) => !wall.unfinished.has(id),
      });
    }
  };
  wall.arrive = (id) => {
    wall.present.add(id);
    return wall.plan.welcome(id);
  };
  wall.said = (what) => diary.filter((entry) => entry.what === what);
  return wall;
}

console.log('\n1. a new planet is welcomed at once');
{
  const wall = wallWith(['a', 'b']);
  wall.run(2);
  check('the camera comes for it', wall.arrive('new') === true);
  wall.run(0.1);
  check('it leaves at once', wall.said('start').length === 1 && wall.said('start')[0].id === 'new');
  wall.run(5);
  const [near] = wall.said('near');
  check('it is near within five seconds', near?.id === 'new', near && `${(near.at - 2).toFixed(1)} s`);
  check('and all the way', wall.plan.closeness === 1);
  wall.run(20);
  const [end] = wall.said('end');
  check('it stays long enough to paint and to look', end.at - near.at > 8 && end.at - near.at < 12, `${(end.at - near.at).toFixed(1)} s with the way back`);
  check('then it is back in the wide view', wall.plan.closeness === 0 && wall.plan.current === null);
}

console.log('\n2. several at once are welcomed one after the other');
{
  const wall = wallWith(['a', 'b']);
  wall.run(1);
  const answers = ['one', 'two', 'three'].map(wall.arrive);
  check('the camera comes for all three', answers.every((answer) => answer === true));
  wall.run(60);
  check('in the order they came', wall.said('near').map(({ id }) => id).join() === 'one,two,three', wall.said('near').map(({ id }) => id).join());
}
{
  const wall = wallWith(['a', 'b']);
  // The worst moment: the camera is just near a planet on its tour.
  wall.run(REST_SECONDS + 6);
  const began = wall.seconds;
  check('the camera was on its tour', wall.plan.current?.kind === 'tour');
  const answers = Array.from({ length: 9 }, (_, index) => wall.arrive(`new-${index}`));
  wall.run(75);
  const arrivals = wall.said('end').filter(({ kind }) => kind === 'arrival');
  check('nine at once do not make a line longer than a minute', arrivals.at(-1).at - began <= 60, `${(arrivals.at(-1).at - began).toFixed(1)} s for ${arrivals.length}`);
  check('the camera says which ones it cannot come for', answers.filter((answer) => !answer).length === 9 - MOST_WAITING);
  wall.run(400);
  const seen = new Set(wall.said('near').map(({ id }) => id));
  check('those have their turn soon after', answers.every((answer, index) => answer || seen.has(`new-${index}`)));
}

console.log('\n3. when nobody arrives, every planet has its turn');
{
  const wall = wallWith(['a', 'b', 'c']);
  wall.run(REST_SECONDS - 1);
  check('the whole galaxy is shown first', wall.diary.length === 0);
  wall.run(300);
  const order = wall.said('near').map(({ id }) => id).join('');
  check('the newest first, one after the other, and again', order.startsWith('cbacba'), order);
  check('they are tours, not arrivals', wall.said('near').every(({ kind }) => kind === 'tour'));
  const [first, second] = wall.said('start');
  const end = wall.said('end')[0];
  check('with the whole galaxy in between', second.at - end.at >= REST_SECONDS - 0.1 && end.at > first.at, `${(second.at - end.at).toFixed(1)} s`);
}
{
  const wall = wallWith([]);
  wall.run(200);
  check('an empty sky has nobody to visit', wall.diary.length === 0);
}

console.log('\n4. it follows what happens in the room');
{
  const wall = wallWith(['a', 'b']);
  wall.run(REST_SECONDS + 7);
  check('a tour is under way', wall.plan.current?.kind === 'tour');
  const arrived = wall.seconds;
  wall.arrive('new');
  wall.run(12);
  const near = wall.said('near').at(-1);
  check('a new planet does not wait for the end of a tour', near.id === 'new');
  check('and the camera hurries back for it', near.at - arrived < 7.5, `${(near.at - arrived).toFixed(1)} s`);
}
{
  const wall = wallWith(['a', 'b']);
  wall.run(REST_SECONDS + 2);
  check('the camera is half way to an old planet', wall.plan.current?.kind === 'tour' && wall.plan.way > 0.3 && wall.plan.way < 0.7, wall.plan.way.toFixed(2));
  const [{ id: interrupted }] = wall.said('start');
  let before = wall.plan.closeness;
  const step = () => {
    wall.run(STEP / 2);
    const moved = wall.plan.closeness - before;
    before = wall.plan.closeness;
    return moved;
  };
  let speed = step();
  wall.arrive('new');
  let jolt = 0;
  for (let index = 0; index < 200; index += 1) {
    const now = step();
    jolt = Math.max(jolt, Math.abs(now - speed));
    speed = now;
  }
  check('it turns round without a jolt', jolt < 0.003, jolt.toFixed(4));
  wall.run(90);
  const order = wall.said('near').map(({ id }) => id);
  check('and comes back later to the one it did not reach', order[0] === 'new' && order[1] === interrupted, order.join());
}
{
  const wall = wallWith(['a']);
  wall.arrive('gone');
  wall.run(5);
  let before = wall.plan.closeness;
  wall.present.delete('gone');
  let largest = 0;
  for (let step = 0; step < 240; step += 1) {
    wall.run(STEP);
    largest = Math.max(largest, Math.abs(wall.plan.closeness - before));
    before = wall.plan.closeness;
  }
  check('when a planet is removed, the camera glides back', wall.plan.current === null && largest < 0.03, `${largest.toFixed(3)} a step`);
}
{
  const wall = wallWith(['a', 'b']);
  wall.unfinished.add('slow');
  wall.arrive('slow');
  wall.run(6);
  check('it waits near a planet that is not finished', wall.plan.closeness === 1 && wall.said('near').length === 0);
  wall.unfinished.delete('slow');
  wall.run(1);
  check('and sees it when it is', wall.said('near').length === 1);
}
{
  const wall = wallWith(['a', 'b']);
  wall.unfinished.add('never');
  wall.arrive('never');
  wall.run(40);
  check('it does not wait for ever', wall.plan.current?.id !== 'never' && wall.said('missed').some(({ id }) => id === 'never'));
}

console.log('\n5. the manager can turn the visits off');
{
  const wall = wallWith(['a', 'b']);
  wall.arrive('one');
  wall.arrive('two');
  wall.run(2);
  wall.allowed = false;
  wall.run(6);
  check('the camera goes back', wall.plan.closeness === 0 && wall.plan.current === null);
  check('nobody who waited is forgotten', wall.said('missed').map(({ id }) => id).sort().join() === 'one,two', wall.said('missed').map(({ id }) => id).join());
  wall.run(200);
  check('and it stays there', wall.said('start').length === 1);
  wall.allowed = true;
  wall.run(12);
  check('whoever missed the visit has the next turn', wall.said('near').at(-1)?.id === 'two', wall.said('near').at(-1)?.id);
}

console.log('\n6. whoever moves the view by hand has it to themselves');
{
  const wall = wallWith(['a', 'b']);
  wall.touring = false;
  wall.run(300);
  check('the camera does not go round on its own', wall.diary.length === 0);
  wall.arrive('new');
  wall.run(5);
  check('but a new planet is welcomed all the same', wall.said('near').at(-1)?.id === 'new');
}
{
  const wall = wallWith(['a', 'b']);
  wall.run(REST_SECONDS + 7);
  wall.touring = false;
  wall.run(6);
  check('a tour ends when somebody takes the view', wall.plan.current === null && wall.plan.closeness === 0);
}

console.log('\n7. nothing is kept for ever');
{
  const plan = wallWith(['a']);
  for (let index = 0; index < 500; index += 1) {
    plan.present = new Set([`${index}`, `${index + 1}`]);
    plan.run(REST_SECONDS / 4);
  }
  check('planets that left are not remembered', plan.plan.visited.size <= 3, `${plan.plan.visited.size}`);
}

if (failures) {
  console.log(`\n${failures} visit plan check(s) failed`);
  process.exit(1);
}
console.log('\nVisit plan checks passed');

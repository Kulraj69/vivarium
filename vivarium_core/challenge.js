// Pure scoring and session logic shared by the offline and hosted builds.
function challengeSession(cases, random = Math.random) {
  const trials = cases.flatMap((data, i) => {
    const scan = data.scans.at(-1);
    return scan.checks.map((check, j) => ({
      id: data.config.seed + '/' + (j + 1),
      index:i, number:j + 1, data, scan, arms:check.arms
    }));
  });
  const byId = new Map(trials.map(t => [t.id, t]));
  if (byId.size !== trials.length) throw new Error('Duplicate challenge identifiers');
  const played = new Map();
  let deck = [], current, locked;
  function shuffle() {
    deck = trials.slice();
    for (let i = deck.length - 1; i > 0; i--) {
      const j = Math.floor(random() * (i + 1));
      [deck[i], deck[j]] = [deck[j], deck[i]];
    }
  }
  function start(trial) {
    current = trial;
    locked = false;
    return current;
  }
  function next() {
    if (!deck.length) shuffle();
    return start(deck.pop());
  }
  function rematch(id) {
    const trial = byId.get(id);
    if (!trial) return null;
    if (!deck.length) shuffle();
    deck = deck.filter(t => id !== t.id);
    return start(trial);
  }
  function stats() {
    const values = Array.from(played.values());
    return {
      wins:values.filter(x => x > 0).length, ties:values.filter(x => x === 0).length,
      losses:values.filter(x => x < 0).length, count:played.size, total:trials.length
    };
  }
  function choose(policy) {
    if (locked || !current || !Object.hasOwn(current.arms,policy)) return null;
    locked = true;
    const model = current.scan.decision.action;
    const difference = current.arms[model].shortfalls - current.arms[policy].shortfalls;
    const replay = played.has(current.id);
    if (!replay) played.set(current.id,difference);
    return {model, difference, replay, stats:stats()};
  }
  function reset() {
    played.clear();
    deck = [];
    return next();
  }
  return {next, rematch, choose, stats, reset};
}
if (typeof module !== 'undefined' && module.exports) module.exports = challengeSession;

// No browser or npm dependencies. Test shared trial logic with every recorded option.
const assert = require('node:assert/strict');
const challengeSession = require('../vivarium_core/challenge.js');
const cases = ['watch','challenge-trade','challenge-dry'].map(f=>require('../rehoboam_examples/'+f+'.json'));
const game = challengeSession(cases,()=>.42);
const seen = new Set();
for (let i=0;i<30;i++){
 const trial=game.next();
 assert(!seen.has(trial.id));
 seen.add(trial.id);
 if(trial.data.keep_exports)assert.equal(game.choose('reserve'),null);
 const tie=game.choose(trial.scan.decision.action);
 assert.equal(tie.difference,0);
 assert(!tie.replay);
 assert.equal(game.choose('shock'),null);
}
assert.deepEqual(game.stats(),{wins:0,ties:30,losses:0,count:30,total:30});
assert.equal(game.rematch('42/11'),null);
assert.equal(game.rematch('__proto__'),null);
for(const id of seen){
 const trial=game.rematch(id);
 const model=trial.scan.decision.action;
 for(const [key,arm] of Object.entries(trial.arms)){
  game.rematch(id);
  const result=game.choose(key);
  assert(result.replay);
  assert.equal(result.stats.count,30);
  assert.equal(result.difference,trial.arms[model].shortfalls-arm.shortfalls);
 }
}
game.reset();
assert.equal(game.stats().count,0);
const friend=challengeSession(cases);
friend.rematch('42/3');
assert.equal(friend.choose('supply').difference,13);
for(let i=0;i<29;i++)assert.notEqual(friend.next().id,'42/3');
console.log('30 unique rounds, all 100 policy scores, replay protection and shared links passed');

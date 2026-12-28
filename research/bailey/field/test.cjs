const {replay,score}=require('./field.cjs')
const assert=require('node:assert/strict')
const codes=[[6,30],[7,33]]
const od=[[0,0,0],[10,0,0]]
const raw=[[0,30,2,0],[1,30,2,0],[1,33,2.01,0]]
const test=mode=>replay(raw,od,codes,mode).counts
assert.equal(test('base').floor,1)
assert.equal(test('base').wrong,1)
assert.equal(test('drop').lost,1)
assert.equal(test('best').wrong,0)
assert.equal(test('bit').veto,1)
assert.throws(()=>replay([...raw,raw[2]],od,codes,'drop'),/duplicated/)
const changed=[[0,30,2,0],[1,33,2,0],[1,30,2.01,0]]
for(const m of ['base','drop','best']){
  assert.deepEqual(replay(raw,od,codes,m).trace,replay(changed,od,codes,m).trace)
}
const f=replay([[0,30,2,0],[1,30,1,0]],[[0,1,0],[2,1,0]],codes,'base')
assert.equal(f.counts.ok,1)
assert(score(f.trace,[[0,2,3,Math.PI/2],[.1,2,3.1,Math.PI/2],
  [1,2,4,Math.PI/2],[1.1,2,4.1,Math.PI/2]]).sse<1e-20)

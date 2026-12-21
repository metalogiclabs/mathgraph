const {compare}=require('./tools/widgets/MathgraphassuranceWidget/MathgraphassuranceWidget.umd.min.js')
const assert=require('node:assert/strict')
function report(...names){return {results:{tests:names.map(name=>({name,status:'passed'})),summary:{tests:names.length,passed:names.length}}}}
const base=report('A','B')
assert.deepEqual(compare(base,report('A','C')).map(r=>r.reason),['Missing','Added','Passed twice'])
for(const bad of [report(),report('A','A'),{},report(' '),{results:{...base.results,summary:{tests:2,passed:1}}}])assert.throws(()=>compare(base,bad))

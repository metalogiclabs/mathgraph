const optimize=require('./optimizer.cjs')
const tasks=JSON.parse(require('node:fs').readFileSync(0,'utf8'))
console.log(JSON.stringify(tasks.map(optimize)))

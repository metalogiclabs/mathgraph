const semver=require(process.env.SEMVER)
const lines=require('fs').readFileSync(0,'utf8').split('\n')
lines.pop()
process.stdout.write(lines.map(x=>Number(semver.valid(x)!==null)).join(''))

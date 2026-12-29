// Independent replay. Enumerate teams left-to-right, unlike Inquiry.worlds.
const {readFileSync} = require('node:fs')
const assert = require('node:assert/strict')
const sizes = [[3,5,3], [4,15,4], [5,52,6], [6,203,8], [7,877,10],
               [8,4140,13], [9,21147,15], [10,115975,18], [11,678570,21]]

function puzzle([a,b,c,d]) {
  const first = a===b || a===c
  const second = (d===b) !== (d===c)
  const answers = !first ? [false, b===c, d===a || d===b, d===b || d===c]
    : second ? [true, true, a===b, a===d]
    : [true, false, b===c, (b===a) !== (b===d)]
  return answers.map(Number).join('')
}

for (const [n, expected, depth] of sizes) {
  const bytes = readFileSync(n + '.ascii')
  const word = i => bytes[i]-33 + 90*(bytes[i+1]-33 + 90*(bytes[i+2]-33 + 90*(bytes[i+3]-33)))
  const teams = [0], leaves = new Set(), transcripts = new Set()
  let longest = 0, count = 0
  function visit(j, highest) {
    if (j < n) {
      for (let k = 0; k <= highest+1; k++) {
        teams[j] = k
        visit(j+1, Math.max(k,highest))
      }
      return
    }
    if (n === 4) transcripts.add(puzzle(teams))
    count++
    let i = 0, d = 0
    for (;;) {
      assert(i+4 <= bytes.length && d <= depth)
      const t = word(i) - 1000000
      if (t < 0) {
        leaves.add(t)
        longest = Math.max(longest,d)
        break
      }
      const a = teams[(t & 15) % n]
      const b = teams[((t >> 4) & 15) % n]
      const c = teams[((t >> 8) & 15) % n]
      const key = a===b ? (b===c ? 7 : 1) : a===c ? 2 : b===c ? 4 : 0
      i += (t & (4096 << key)) ? 8 : word(i+4)
      d++
    }
  }
  visit(1,0)
  if (n === 4) assert.equal(transcripts.size,15)
  assert.deepEqual([count,leaves.size,longest],[expected,expected,depth])
  console.log({n,count,distinct:leaves.size,longest})
}

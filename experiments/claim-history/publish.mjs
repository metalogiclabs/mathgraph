// Publish only the qualified, deterministic receipt from this run's read-only job.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {buildAdvisoryCheck} from '../../controller/integrations/mathgraph-check-github/advisory-publisher-v1.mjs';

const repository = 'metalogiclabs/mathgraph';
const sha = process.env.GITHUB_SHA;
const run = process.env.GITHUB_RUN_ID;
const attempt = process.env.GITHUB_RUN_ATTEMPT;
const name = 'MathGraph Check / claim history';
const bytes = readFileSync('receipt/history.json');
assert.equal(createHash('sha256').update(bytes).digest('hex'),
  '93ff919055e603ce7b04e5ac095956e5bf40b8e0c3abff9354b623b87e7d8110');
const {repository: subject, rows} = JSON.parse(bytes);
const commit = i => '[' + rows[i].sha.slice(0, 8) + '](https://github.com/' + subject + '/commit/' + rows[i].sha + ')';

async function api(path, method = 'GET', body) {
  const response = await fetch('https://api.github.com/repos/' + repository + path, {
    method, headers: {Authorization: 'Bearer ' + (path.startsWith('/actions/') ? process.env.ACTIONS_TOKEN : process.env.APP_TOKEN), Accept: 'application/vnd.github+json'},
    body: body && JSON.stringify(body),
  });
  if (!response.ok) throw Error(method + ' ' + path + ' HTTP ' + response.status);
  return response.json();
}

const {jobs} = await api('/actions/runs/' + run + '/attempts/' + attempt + '/jobs');
const producer = jobs.find(job => job.name === 'Replay 52 revisions');
assert.equal(producer?.head_sha, sha);
assert.equal(producer?.conclusion, 'success');
const report = {source: {repository, head_sha: sha}, permission: 'ADVISORY_ONLY',
  scope: 'GITHUB_CHECK_RUN_OBSERVATION_ONLY', status: 'OBSERVED', evidence: [producer.html_url],
  results: [{id: 'Pinned numeric_range caller-history replay', status: 'OBSERVED'}]};
const check = buildAdvisoryCheck(report, {repository, sha});
check.name = name;
check.external_id = 'mathgraph:claim-history:numeric-range:' + sha;
check.details_url = producer.html_url;
check.output.title = 'numeric_range equality and dictionary lookup above sys.maxsize';
check.output.summary += '\n\nHistorical subject: ' + subject + ' on 64-bit CPython.\n\n' +
  '| Last pass before failure | First failed | Restored | Last verified |\n|---|---|---|---|\n| ' +
  [0, 1, 42, 51].map(commit).join(' | ') + ' |\n\nBoth operations raised OverflowError for 41 consecutive revisions. ' +
  'The built-in range and small numeric_range controls passed on all 52. [Replay and receipt](' + producer.html_url + ').';
const list = await api('/commits/' + sha + '/check-runs?app_id=5308912&check_name=' + encodeURIComponent(name));
const previous = list.check_runs.find(c => c.external_id === check.external_id);
let result;
if (previous) {
  const {head_sha, ...update} = check;
  result = await api('/check-runs/' + previous.id, 'PATCH', update);
} else {
  result = await api('/check-runs', 'POST', check);
}
const observed = await api('/check-runs/' + result.id);
assert.equal(observed.app.id, 5308912);
assert.equal(observed.head_sha, sha);
assert.equal(observed.conclusion, 'neutral');
assert.equal(observed.output.summary, check.output.summary);
console.log(observed.html_url);

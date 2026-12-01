import assert from 'node:assert/strict';
import fs from 'node:fs';
const env = process.env;
const repo = 'metalogiclabs/mathgraph';
const event = JSON.parse(fs.readFileSync(env.GITHUB_EVENT_PATH));
const pr = event.pull_request;
const sha = pr?.head.sha ?? event.after;
const base = pr?.base.sha ?? sha;
const run = 'https://github.com/' + repo + '/actions/runs/' + env.GITHUB_RUN_ID;
const api = async (path, method='GET', body) => {
  for (let attempt=0; attempt<6; attempt++) {
    const res = await fetch('https://api.github.com/repos/' + repo + path, {method,
      headers: {Authorization: 'Bearer ' + env.APP_TOKEN, Accept: 'application/vnd.github+json'},
      body: body && JSON.stringify(body)});
    if (res.ok) return res.json();
    if (method !== 'GET' || ![404,502,503].includes(res.status) || attempt === 5)
      throw Error(method + ' ' + path + ' HTTP ' + res.status);
    await new Promise(resolve => setTimeout(resolve, 1000 * (attempt+1)));
  }
};
assert.equal(env.GITHUB_REPOSITORY, repo);
if (pr) {
  const current = await api('/pulls/' + pr.number);
  if (current.head.sha !== sha || current.base.sha !== base || current.state !== 'open') {
    console.log('Superseded before publication'); process.exit(0);
  }
}
const evidence = JSON.parse(env.RECEIPT || '{"adoption":"UNAVAILABLE","outcome":"UNKNOWN"}');
assert(['PASS','FAIL','UNKNOWN'].includes(evidence.outcome));
const file = '.mathgraph/claims/numeric-range.json';
const claim = JSON.parse(fs.readFileSync(new URL('./candidate.json', import.meta.url)));
const params = new URLSearchParams({filename:file,value:JSON.stringify(claim,null,2)+'\n',message:'Adopt numeric-range-large-key'});
const root = 'https://github.com/' + repo;
const adoption = root + '/new/pilot/adopt-claim?' + params;
const title = evidence.adoption + ' · ' + evidence.outcome;
const source = evidence.subject ? '[more-itertools@' + evidence.subject.slice(0,8) + '](https://github.com/more-itertools/more-itertools/commit/' + evidence.subject + ')' : 'unmeasured';
const decision = evidence.adoption.startsWith('ADOPTED') ?
  '[Adopted declaration](' + root + '/blob/' + base + '/' + file + ') · [Decision history](' + root + '/commits/' + base + '/' + file + ')' :
  evidence.adoption === 'PROPOSED' ? '[Review proposed declaration](' + root + '/blob/' + sha + '/' + file + ')' : '[Adopt this claim](' + adoption + ')';
const summary = [claim.behavior, decision + ' · [Original evidence](' + claim.source_pr + ')',
  'Subject: ' + source, 'Verifier: [' + base.slice(0,8) + '](' + root + '/commit/' + base + ')',
  'Observed: ' + JSON.stringify(evidence.observed ?? null), 'Runtime image: ' + (env.IMAGE_ID || 'unavailable'),
  'A PASS covers this caller and its two controls on 64-bit CPython. A FAIL is an observed discrepancy. UNKNOWN means evidence is unavailable.',
  '[Run and evidence](' + run + ')'].join('\n\n');
const name = 'MathGraph Check / adopted claim';
const external_id = 'mathgraph:numeric-range-large-key:' + (pr ? 'pr-' + pr.number : 'branch') + ':' + base + ':' + sha;
const checks = await api('/commits/' + sha + '/check-runs?app_id=5308912&check_name=' + encodeURIComponent(name));
const prior = checks.check_runs.find(c => c.external_id === external_id);
const body = {name,external_id,status:'completed',conclusion:'neutral',details_url:run,output:{title,summary}};
const result = prior ? await api('/check-runs/'+prior.id,'PATCH',body) :
  await api('/check-runs','POST',{...body,head_sha:sha});
const readback = await api('/check-runs/'+result.id);
assert.equal(readback.app.id,5308912);
assert.equal(readback.head_sha,sha);
assert.equal(readback.output.summary,summary);
assert.equal(readback.output.title,title);
console.log(title,readback.html_url);

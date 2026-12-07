import test from 'node:test';
import assert from 'node:assert/strict';
import {withdrawalEvent,withdrawDemoComments} from './mention-actions-demo-v1.mjs';

const repo='metalogiclabs/mathgraph';
const event=()=>({action:'synchronize',number:316,repository:{full_name:repo},
 pull_request:{head:{repo:{full_name:repo}},base:{repo:{full_name:repo}}}});

test('withdrawal admits only an owned synchronize event',()=>{
 assert.equal(withdrawalEvent('pull_request',event()),true);
 for(const name of ['pull_request_target','issue_comment','workflow_dispatch'])assert.equal(withdrawalEvent(name,event()),false);
 for(const change of [e=>e.action='opened',e=>e.number=0,e=>e.repository.full_name='another/repo',
  e=>e.pull_request.head.repo.full_name='another/repo',e=>e.pull_request.base.repo.full_name='another/repo',
  e=>delete e.pull_request]){const e=event();change(e);assert.equal(withdrawalEvent('pull_request',e),false);}
});

test('withdrawal removes only stale bot observations and never reads subject code',async()=>{
 const old='a'.repeat(40),head='b'.repeat(40),calls=[];
 const body='<!-- mathgraph-actions-demo-v1:123 -->\n<!-- mathgraph-source:'+old+' -->\nOld result';
 const comments=[{id:1,user:{login:'mathgraph-check[bot]'},body},
  {id:2,user:{login:'heathsanchez'},body},
  {id:3,user:{login:'github-actions[bot]'},body:body.replace(old,head)}];
 const api=async(path,options={})=>{calls.push([path,options]);
  if(path==='/repos/'+repo+'/pulls/316')return {head:{sha:head}};
  if(path.endsWith('/comments?per_page=100'))return comments;
  assert.equal(path,'/repos/'+repo+'/issues/comments/1');assert.equal(options.method,'PATCH');
  assert.match(options.body.body,/Source changed/);return {};};
 assert.equal(await withdrawDemoComments({api,root:'/repos/'+repo,number:316}),1);
 assert.equal(calls.length,3);
});

const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
let widget;
const define=(_deps,factory)=>{widget=factory({h:()=>{}})}; define.amd=true;
vm.runInNewContext(fs.readFileSync(path.join(__dirname,'../tools/widgets/MathgraphassuranceWidget/MathgraphassuranceWidget.umd.min.js'),'utf8'),{define});
const {evaluate,observer}=widget.mathgraphPolicy;
const t=1700000000000;
const make=(over={})=>JSON.stringify({mode:'demo',issued_ms:t,expires_ms:t+30000,status:1,claims:[1,1,1],reason:'SYNTHETIC_BASELINE',head:'',revision:'',contract:'',outcome:'UNRESOLVED',...over});
const check=(raw,limit,now,mode,status,reason)=>{const r=evaluate(raw,limit,now,mode);assert.equal(r.status,status);assert.equal(r.reason,reason)};
test('lifecycle preserves selective withdrawal',()=>{
 check(make(),null,t,'demo',1,'SYNTHETIC_BASELINE');
 check(make({status:2,claims:[1,2,2],reason:'SYNTHETIC_WRONG_FRAME'}),null,t,'demo',2,'SYNTHETIC_WRONG_FRAME');
 const r=evaluate(make({status:0,claims:[1,1,0],reason:'SYNTHETIC_WITHDRAWAL'}),null,t,'demo');
 assert.equal(r.status,0);assert.equal(JSON.stringify(r.claims),'[1,1,0]');
 check(make({reason:'SYNTHETIC_FRESH'}),null,t,'demo',1,'SYNTHETIC_FRESH');
});
test('expiry, malformed values, future time, mixed mode and aggregate fail closed',()=>{
 check(make(),'STALE',t,'demo',0,'PUBLISHER_STALE');
 check(make(),null,t+30000,'demo',0,'PUBLISHER_STALE');
 check(make({issued_ms:t+5000,expires_ms:t+6000}),null,t,'demo',0,'INVALID_TIME');
 check(make({expires_ms:t+30001}),null,t,'demo',0,'INVALID_TIME');
 check(make({status:1,claims:[0,1,1]}),null,t,'demo',0,'AGGREGATE_MISMATCH');
 check(make({claims:['1',1,1]}),null,t,'demo',0,'INVALID_VERDICT');
 check(make(),null,t,'recorded',0,'MALFORMED_READBACK');
 check('not JSON',null,t,'demo',0,'MALFORMED_READBACK');
});
test('recorded identity and shorter monitor lease',()=>{
 const data={mode:'recorded',issued_ms:t,expires_ms:t+8000,reason:'RECORDED_NOT_LIVE',head:'a'.repeat(64),revision:'b'.repeat(40),contract:'c'.repeat(64)};
 check(make(data),null,t,'recorded',1,'RECORDED_NOT_LIVE');
 check(make({...data,revision:''}),null,t,'recorded',0,'IDENTITY_MISMATCH');
 check(make(data),null,t+8000,'recorded',0,'PUBLISHER_STALE');
 check(make({...data,expires_ms:t+8001}),null,t,'recorded',0,'INVALID_TIME');
 check(make({...data,reason:'NO_CURRENT_EVIDENCE'}),null,t,'recorded',0,'NO_CURRENT_EVIDENCE');
});
test('frozen browser poll, hide and clock rollback withdraw',()=>{
 const o=observer('demo',t,100);
 const row=[make(),null,1];
 assert.equal(o.read(row,t,100,true).status,1);
 assert.equal(o.read(row,t+3000,3100,true).reason,'MONITOR_STALE');
 assert.equal(o.read([make(),null,2],t+3100,3200,true).status,1);
 assert.equal(o.read([make(),null,2],t+3200,3300,false).reason,'HIDDEN');
 assert.equal(o.read([make(),null,2],t+3300,3400,true).reason,'MONITOR_STALE');
 assert.equal(o.read([make(),null,3],t+3400,3500,true).status,1);
 assert.equal(o.read([make(),null,4],t-3000,3600,true).reason,'CLOCK_CHANGED');
});
test('unchanged 7.6 polls prove readback without renewing the observation',()=>{
 const o=observer('demo',t,0), raw=make();
 const read=(ms,n)=>o.read([raw,null,Math.min(n,10)+1],t+ms,ms,true,n);
 for(let n=0;n<=20;n++) assert.equal(read(500*n,n).status,1);
 assert.equal(read(13000,20).reason,'MONITOR_STALE');
 assert.equal(read(13500,21).issued_ms,t);
 assert.equal(read(30000,54).reason,'PUBLISHER_STALE');
});

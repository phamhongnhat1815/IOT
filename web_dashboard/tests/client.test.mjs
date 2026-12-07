import test from 'node:test';
import assert from 'node:assert/strict';
import {escapeHtml,normalizeApiUrl,devicePath,request,stepBars,metricWarning} from '../dist/client.mjs';
test('URLs keep credentials out and enforce HTTPS for hosted pages',()=>{
 assert.equal(normalizeApiUrl(' http://127.0.0.1:8000/ ','http://127.0.0.1:8000'),'http://127.0.0.1:8000');
 assert.equal(normalizeApiUrl('https://api.example.org','https://web.example.org'),'https://api.example.org');
 for(const value of ['https://user:password@example.org','https://api.example.org/?token=secret','https://api.example.org/v1','javascript:alert(1)','http://example.org'])assert.throws(()=>normalizeApiUrl(value,'http://127.0.0.1:8000'));
 assert.throws(()=>normalizeApiUrl('http://192.168.1.10:8000','https://web.example.org'),/HTTPS/);
});
test('Server content is escaped and device paths cannot inject a route',()=>{
 assert.equal(escapeHtml('<img src=x onerror="alert(1)">'), '&lt;img src=x onerror=&quot;alert(1)&quot;&gt;');
 assert.equal(devicePath('a/b?x=1'),'/devices/a%2Fb%3Fx%3D1');
});
test('Missing step days remain missing, measured zero remains zero',()=>{
 const bars=stepBars([null,0,20,40,null,80,100]);assert.equal(bars[0].value,null);assert.equal(bars[1].value,0);assert.equal(bars[6].height,112);
 assert.equal(stepBars(null).filter(r=>r.value===null).length,7);
});
test('Only valid values outside enabled limits get a warning',()=>{
 const limits={bpm:{enabled:true,low:60,high:100},object_temp:{enabled:true,low:30,high:40}};
 assert.equal(metricWarning({bpm:110},'bpm',limits),true);
 assert.equal(Boolean(metricWarning({bpm:null},'bpm',limits)),false);
 assert.equal(Boolean(metricWarning({object_temp:45,temperature_stable:false},'object_temp',limits)),false);
});
test('Authenticated requests use a header, no cookie, and no URL secret',async()=>{
 const original=globalThis.fetch;
 globalThis.fetch=async(url,options)=>{assert.equal(url,'https://api.example.org/v1/profile');assert.equal(options.headers.Authorization,'Bearer secret-test-key');assert.equal(options.credentials,'omit');assert.equal(options.cache,'no-store');return new Response(JSON.stringify({id:'one'}));};
 try{assert.deepEqual(await request({origin:'https://api.example.org',token:'secret-test-key'},'/profile'),{id:'one'});}finally{globalThis.fetch=original;}
});
test('API errors propagate instead of generating sample data',async()=>{
 const original=globalThis.fetch;globalThis.fetch=async()=>new Response(JSON.stringify({detail:'Không được phép'}),{status:403});
 try{await assert.rejects(request({origin:'https://api.example.org',token:'x'},'/profile'),e=>e.status===403&&e.message==='Không được phép');}finally{globalThis.fetch=original;}
});

import test from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { normalizeUrl, request, devicePath } from '../src/api.ts';

test('Expo fingerprint ignore rules remain compatible with patched minimatch',()=>{
  const require = createRequire(import.meta.url);
  const {isIgnoredPath} = require('@expo/fingerprint/build/utils/Path');
  assert.equal(isIgnoredPath('src/App.tsx',['**/*.tsx']),true);
  assert.equal(isIgnoredPath('src/App.tsx',['assets/**']),false);
  assert.equal(isIgnoredPath('assets/icon.png',['assets/**']),true);
});

test('Only HTTPS or a local test address can carry access credentials', () => {
  assert.equal(normalizeUrl(' http://192.168.1.20:8000/ '),'http://192.168.1.20:8000');
  assert.equal(normalizeUrl('https://api.example.org'), 'https://api.example.org');
  for (const value of ['http://example.org','https://user:pass@example.org','https://example.org/?key=secret','ftp://192.168.1.1','https://example.org/api']) {
    assert.throws(()=>normalizeUrl(value));
  }
});
test('Device IDs cannot inject another path',()=>assert.equal(devicePath('a/b?x=1'),'/devices/a%2Fb%3Fx%3D1'));
test('Authentication and body are sent without credentials in URL',async()=>{
  const original = globalThis.fetch;
  globalThis.fetch = async (url, init)=>{
    assert.equal(url,'http://192.168.1.2:8000/v1/profile');
    assert.equal(init.headers.Authorization,'Bearer test-key');
    assert.deepEqual(JSON.parse(init.body),{test:true});
    return new Response(JSON.stringify({ok:true}),{status:200});
  };
  try { assert.deepEqual(await request({url:'http://192.168.1.2:8000',key:'test-key'},'/profile','POST',{test:true}),{ok:true}); }
  finally {globalThis.fetch=original;}
});
test('API failures are not silently converted into demo data',async()=>{
  const original = globalThis.fetch;
  globalThis.fetch=async()=>new Response(JSON.stringify({detail:'Không có quyền'}),{status:403});
  try {await assert.rejects(request({url:'http://127.0.0.1:8000',key:'key'},'/profile'),/Không có quyền/);}
  finally {globalThis.fetch=original;}
});

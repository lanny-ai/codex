"use strict";
// Exercise the fully packaged function offline. No live key or account is needed.
const assert=require("node:assert/strict");
const fs=require("node:fs");
const os=require("node:os");
const path=require("node:path");
const dir=fs.mkdtempSync(path.join(os.tmpdir(),"room-mcp-test-"));
try {
  const stage=path.join(dir,"stage");
  require("node:child_process").execFileSync(process.execPath,[path.join(__dirname,"build.cjs"),stage]);
  const key=fs.readFileSync(path.join(stage,"access"),"utf8");
  const file=path.join(stage,"api/mcp/[key].js");
  assert(!fs.readFileSync(file,"utf8").includes(key));
  const endpoint=require(file);
  function request(body, token=key, origin){
    const req={method:"POST",headers:{"content-type":"application/json",origin},query:{key:token},body};
    const res={setHeader(){},end(text){this.data=text&&JSON.parse(text)}};
    endpoint(req,res);
    return res;
  }
  function rpc(method,params={}){
    const r=request({id:1,jsonrpc:"2.0",method,params});
    assert.equal(r.statusCode,200);
    return r.data;
  }
  const run=(name,args={})=>rpc("tools/call",{name:"buildroom_test_"+name,arguments:args}).result;
  assert.equal(request({},"").statusCode,404);
  assert.equal(request({},key,"https://example.org").statusCode,403);
  assert.equal(rpc("initialize",{protocolVersion:"2025-06-18"}).result.protocolVersion,"2025-06-18");
  assert.equal(request({jsonrpc:"2.0",method:"notifications/initialized"}).statusCode,202);
  const tools=rpc("tools/list").result.tools;
  assert.equal(tools.length,4);
  assert(tools.every(t=>t.annotations.readOnlyHint));
  assert.equal(rpc("tools/call",{name:"buildroom_report"}).error.code,-32602);
  const rows=run("catalog").content[0].text.split("\n");
  assert.equal(rows.length,50);
  for(const row of rows){
    const skill=row.split(" | ")[0];
    assert.equal(run("start",{skill}).isError,false);
  }
  const skill="buildroom-os";
  assert.equal(run("reference",{skill,path:"references/first-win.md"}).isError,false);
  assert.equal(run("reference",{skill,path:"../../access"}).isError,true);
  assert.equal(run("start",{skill:"constructor"}).isError,true);
  assert.equal(run("start",{skill,page:0}).isError,true);
  assert.equal(run("start",{skill,context:"fixture"}).isError,true);
  assert.equal(request({},"f".repeat(64)).statusCode,404);
  const now=Date.now;
  try{
    Date.now=()=>now()+61*86400000;
    assert.equal(request({}).statusCode,404);
  }finally{Date.now=now}
  console.log("PASS · 50 sessions, reference access, invalid credentials, invalid requests and expiry");
} finally {
  fs.rmSync(dir,{recursive:true,force:true});
}

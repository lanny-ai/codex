"use strict";
// Build a standalone Vercel function. The access key stays outside deployment files.
const {randomBytes,createHash,createCipheriv}=require("node:crypto");
const {readFileSync,writeFileSync,mkdirSync}=require("node:fs");
const {join}=require("node:path");
const {brotliCompressSync,constants}=require("node:zlib");
const {execFileSync}=require("node:child_process");
const dir=process.argv[2];
if(!dir)throw Error("Supply an empty private staging directory outside the repository.");
mkdirSync(dir,{mode:0o700});
const catalog=execFileSync("python3",["-B",join(__dirname,"catalog.py")],{maxBuffer:16000000});
const data=brotliCompressSync(catalog,{params:{[constants.BROTLI_PARAM_QUALITY]:7}});
const key=randomBytes(32),iv=randomBytes(12);
const cipher=createCipheriv("aes-256-gcm",key,iv);
const body=Buffer.concat([cipher.update(data),cipher.final()]);
const payload={
  digest:createHash("sha256").update(key).digest("hex"),
  expires:Date.now()+60*86400000,
  encrypted:Buffer.concat([iv,cipher.getAuthTag(),body]).toString("base64")
};
const out=join(dir,"api/mcp");
mkdirSync(out,{recursive:true});
const code=readFileSync(join(__dirname,"handler.js"),"utf8")
  .replace('require("./protocol.cjs")',()=>'(function(){const module={};\n'+readFileSync(join(__dirname,"protocol.cjs"),"utf8")+'\nreturn module.exports;})()')
  .replace('require("./payload.json")',()=>JSON.stringify(payload));
writeFileSync(join(out,"[key].js"),code);
writeFileSync(join(dir,"access"),key.toString("hex"),{mode:0o600,flag:"wx"});
console.log(JSON.stringify({expires:new Date(payload.expires),bytes:code.length}));

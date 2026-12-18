"use strict";
const crypto = require("node:crypto");
const {brotliDecompressSync} = require("node:zlib");
const protocol = require("./protocol.cjs");
const {digest,expires,encrypted} = require("./payload.json");
let handle;

function authorize(key) {
  if (typeof key !== "string" || !/^[a-f0-9]{64}$/.test(key) || Date.now() >= expires) return false;
  const bytes = Buffer.from(key, "hex");
  if (!crypto.timingSafeEqual(crypto.createHash("sha256").update(bytes).digest(),Buffer.from(digest,"hex"))) return false;
  if (!handle) {
    const blob = Buffer.from(encrypted,"base64");
    const decipher = crypto.createDecipheriv("aes-256-gcm",bytes,blob.subarray(0,12));
    decipher.setAuthTag(blob.subarray(12,28));
    const compressed = Buffer.concat([decipher.update(blob.subarray(28)),decipher.final()]);
    handle = protocol(JSON.parse(brotliDecompressSync(compressed)));
  }
  return true;
}

module.exports = function endpoint(req,res){
  res.setHeader("Cache-Control","private, no-store");
  res.setHeader("Referrer-Policy","no-referrer");
  res.setHeader("X-Robots-Tag","noindex, nofollow, noarchive");
  res.setHeader("X-Content-Type-Options","nosniff");
  const finish = (status,body="")=>{res.statusCode=status;res.end(body)};
  if (!authorize(req.query?.key)) return finish(404);
  const origin=req.headers.origin;
  if (origin && !["https://claude.ai","https://chatgpt.com"].includes(origin)) return finish(403);
  if (req.method!=="POST") {
    res.setHeader("Allow","POST");
    return finish(405,"Copy this private address into your MCP client. Use Claude or Codex to start a session.");
  }
  if (!/^application\/json(?:\s*;|$)/i.test(req.headers["content-type"]||"")) return finish(415);
  if (Number(req.headers["content-length"])>65536) return finish(413);
  res.setHeader("Content-Type","application/json; charset=utf-8");
  let result;
  try {result=handle(req.body)}
  catch {return finish(400,JSON.stringify({jsonrpc:"2.0",id:null,error:{code:-32700,message:"Parse error"}}))}
  if (!result) return finish(202);
  return finish(200,JSON.stringify(result));
};

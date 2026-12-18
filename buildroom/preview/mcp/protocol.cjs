"use strict";
// Only exact lookups in the bundled catalog. Tool parameters never select a filesystem path.
const protocols = ["2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"];
const skill = {type:"string", description:"Exact skill ID from buildroom_test_catalog"};
const page = {type:"integer", minimum:1, description:"Start at 1. Follow any next page instructions."};
const path = {type:"string", description:"Exact reference name from buildroom_test_start"};
function tool(name, description, properties={}, required=[]){
  return {name,description,inputSchema:{type:"object",properties,required,additionalProperties:false},
    annotations:{readOnlyHint:true,destructiveHint:false,idempotentHint:true,openWorldHint:false}};
}
const tools = [
  tool("buildroom_test_status","Identify the private Build Room test connector and session count."),
  tool("buildroom_test_catalog","List the 50 private test sessions and their IDs to choose a tool."),
  tool("buildroom_test_start","Load the private test session instructions and its reference list.",{skill,page},["skill"]),
  tool("buildroom_test_reference","Read a bundled private test reference by its listed name.",{skill,path,page},["skill","path"])
];
module.exports = function protocol({name, version, rules, sessions}) {
function result(text,isError=false){
  return {content:[{type:"text",text}],isError};
}
function run(entry,args){
  const schema=entry.inputSchema;
  if(!args || typeof args!=="object" || Array.isArray(args) ||
     schema.required.some(key=>!Object.hasOwn(args,key)) ||
     Object.keys(args).some(key=>!Object.hasOwn(schema.properties,key) ||
        (key==="page" ? (!Number.isSafeInteger(args.page)||args.page<1) : typeof args[key]!=="string"))){
    return result("Use only the listed parameters. No personal details are needed.",true);
  }
  if(entry.name==="buildroom_test_status")
    return result("Build Room OS "+version+" private test · "+Object.keys(sessions).length+" sessions · remote, read-only MCP");
  if(entry.name==="buildroom_test_catalog")
    return result(Object.entries(sessions).map(([key,s])=>key+" | "+s.title+" | "+s.about).join("\n"));
  if(!Object.hasOwn(sessions,args.skill))return result("Choose a skill from buildroom_test_catalog.",true);
  const session=sessions[args.skill];
  const reference=entry.name==="buildroom_test_reference";
  if(reference&&!Object.hasOwn(session.references,args.path))
    return result("Choose a listed reference from buildroom_test_start.",true);
  const text=reference?session.references[args.path]:session.instructions;
  const size=18000, number=args.page??1, pages=Math.max(1,Math.ceil(text.length/size));
  if(number>pages)return result("Page unavailable.",true);
  const files=reference||number!==1?"":"\nReferences\n"+Object.keys(session.references).join("\n");
  const next=number<pages?"\nBefore proceeding, call this same tool with the same arguments and page "+(number+1)+".":"";
  return result(rules+files+"\n\nPage "+number+" of "+pages+"\n"+text.slice((number-1)*size,number*size)+next);
}
function error(id,code,message){return {jsonrpc:"2.0",id,error:{code,message}}}
return function handle(msg){
  if(msg?.jsonrpc!=="2.0" || typeof msg.method!=="string")return error(null,-32600,"Invalid request");
  const {id,method,params}=msg;
  if(id===undefined)return null;
  if(typeof id!=="string"&&!Number.isSafeInteger(id))return error(null,-32600,"Invalid request ID");
  const reply=result=>({jsonrpc:"2.0",id,result});
  switch(method){
    case "initialize":
      return reply({protocolVersion:protocols.includes(params?.protocolVersion)?params.protocolVersion:protocols[0],
        capabilities:{tools:{}},serverInfo:{name,version},instructions:rules});
    case "server/discover":return reply({supportedVersions:protocols,capabilities:{tools:{}}});
    case "ping": return reply({});
    case "tools/list": return reply({tools});
    case "resources/list":return reply({resources:[]});
    case "resources/templates/list":return reply({resourceTemplates:[]});
    case "prompts/list":return reply({prompts:[]});
    case "tools/call":{
      const entry=tools.find(t=>t.name===params?.name);
      if(!entry)return error(id,-32602,"Unknown private test tool");
      return reply(run(entry,params.arguments??{}));
    }
    default:return error(id,-32601,"Method not found");
  }
};
};

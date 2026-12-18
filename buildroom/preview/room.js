"use strict";
const $=id=>document.getElementById(id);
const glyphs={
 home:"M3 10l9-7 9 7v11h-6v-7H9v7H3z",
 tools:"M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
 briefcase:"M3 7h18v14H3zM8 7V4h8v3M3 11q9 5 18 0M12 12v4",
 folder:"M2 5h8l2 3h10v12H2zM3 11h18",
 book:"M12 6Q6 3 2 5v14q4-2 10 1 6-3 10-1V5q-5-2-10 1v14",
 file:"M5 2h9l5 5v15H5zM14 2v6h5M8 12h8M8 16h6",
 play:"M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M10 8l6 4-6 4z",
 download:"M12 3v12m-5-5 5 5 5-5M3 15v6h18v-6",
 upload:"M12 16V3M7 8l5-5 5 5M3 15v6h18v-6",
 lock:"M5 10h14v11H5zM8 10V7a4 4 0 1 1 8 0v3M12 14v3",
 connect:"M10 14a5 5 0 0 0 7 0l4-4a5 5 0 0 0-7-7l-2 2M14 10a5 5 0 0 0-7 0l-4 4a5 5 0 0 0 7 7l2-2",
 help:"M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M9 9a3 3 0 1 1 5 2l-2 2v1m0 3v.1",
 search:"M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0M15 15l6 6",
 arrow:"M5 19 19 5M6 5h13v13",
 intro:"M21 10a9 8 0 0 1-9 8l-7 3 1-5a9 8 0 1 1 15-6ZM8 9h8m-8 4h5",
 phone:"M3 4l5-2 3 6-3 2q2 4 6 6l2-3 6 3-2 5C12 22 2 12 3 4z",
 mail:"M2 5h20v14H2zM2 6l10 7L22 6",
 compass:"M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M16 8l-2.3 5.7L8 16l2.3-5.7Z",
 target:"M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0m-5 0v.1",
 people:"M13 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0M2 21a7 7 0 0 1 14 0m0-17a4 4 0 0 1 0 8m2 3q4 1 4 6",
 spark:"M12 2q1 9 10 10-9 1-10 10Q11 13 2 12 11 11 12 2ZM4 2v4M2 4h4",
 layer:"M2 7l10-5 10 5-10 5ZM2 12l10 5 10-5M2 17l10 5 10-5",
 pen:"M3 21l2-7L17 2l5 5-12 12ZM14 5l5 5M5 14l5 5"
};
function icon(name,size=19){
 const el=document.createElementNS('http://www.w3.org/2000/svg','svg');
 for(const [k,v] of Object.entries({width:size,height:size,viewBox:'0 0 24 24',fill:'none',stroke:'currentColor','stroke-width':1.7,'stroke-linejoin':'round','stroke-linecap':'round','aria-hidden':'true'}))el.setAttribute(k,v);
 const p=document.createElementNS(el.namespaceURI,'path');p.setAttribute('d',glyphs[name]);el.append(p);return el;
}
document.querySelectorAll('[data-icon]').forEach(el=>el.prepend(icon(el.dataset.icon)));
function el(tag,text='',cls=''){const n=document.createElement(tag);n.className=cls;n.textContent=text;return n}
function button(text,fn,cls='secondary'){const b=el('button',text,cls);b.type='button';b.onclick=fn;return b}
function link(text,href,cls='secondary'){const a=el('a',text,cls);a.href=href;if(href.startsWith('https://')){a.target='_blank';a.rel='noopener noreferrer'}return a}
function dialog(title,...nodes){
 $('modal-title').textContent=title;
 $('content').replaceChildren(...nodes);
 if(!$('modal').open)$('modal').showModal();
}
function actions(...nodes){const box=el('div','','actions');box.append(...nodes);return box}
function closeModal(){$('modal').close()}
$('close').onclick=closeModal;
let toastTimer;
function notice(text){
 $('notice').textContent=text;$('notice').hidden=false;clearTimeout(toastTimer);
 toastTimer=setTimeout(()=>$('notice').hidden=true,4500);
}
function download(name,text){
 const url=URL.createObjectURL(new Blob([text],{type:'text/plain;charset=utf-8'}));
 const a=link('',url);a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),5000);
}
async function copy(text,btn){
 try{await navigator.clipboard.writeText(text);if(btn)btn.textContent='Copied';else notice('Copied to clipboard.')}
 catch{const t=el('textarea');t.value=text;t.rows=6;t.readOnly=true;
 if($('modal').open)$('content').append(t);else dialog('Copy this text',t);t.select()}
}
const quick=[
 {slug:'os',name:'Introduce my business',about:'Write a clear, one-sentence introduction.',say:'What do I say about my business?',icon:'intro'},
 {slug:'os',name:'Prepare for a call',about:'Get an opener, questions and a next step.',say:'I have a call today. Give me a short call card.',icon:'phone'},
 {slug:'os',name:'Follow up on a quote',about:'Draft a friendly message without pressure.',say:'Help me follow up on a quote.',icon:'mail'}
];
const groups={all:'All',foundation:'Foundation',clients:'Get clients',convert:'Sales',start:'Build',run:'Operations',think:'Ideas'};
const marks={foundation:'target',clients:'people',convert:'mail',start:'layer',run:'briefcase',think:'spark',os:'compass','discovery-engine':'search','offer-page-copy':'pen',autopilot:'spark','ideal-client-avatar':'people'};
const storeKey='br-private-profile-v1',sessionKey='br-private-connect';
const fields=['company','offer','audience','result','notes'];
let business={},drafts=[],remember=false,tools=[],group='all',active=null,routeKey='',editing=null;
let sid='',status='closed',timer,busy=false,conversation=false,received='',asked='',pending='',resumeRoute='';
try{
 const data=JSON.parse(localStorage.getItem(storeKey)||'null')||JSON.parse(sessionStorage.getItem(storeKey)||'null');
 if(data){business=data.business||{};drafts=data.drafts||[];remember=!!data.remember}
 sid=sessionStorage.getItem(sessionKey)||'';
 resumeRoute=sessionStorage.getItem(sessionKey+'-route')||'';
}catch{}
function persist(){
 try{
  const data=JSON.stringify({business,drafts,remember});
  const chosen=remember?localStorage:sessionStorage,other=remember?sessionStorage:localStorage;
  chosen.setItem(storeKey,data);other.removeItem(storeKey);
 }catch{notice('Browser storage unavailable. Export your work before leaving.')}
 $('draft-count').textContent=drafts.length;
}
function profileText(){
 return ['Business','Offer','Customers','Result','Additional information'].map((s,i)=>business[fields[i]]?s+': '+business[fields[i]]:'').filter(Boolean).join('\n');
}
function profileForm(){
 for(const id of fields)$(id).value=business[id]||'';
 $('remember').checked=remember;
}
function snapshot(){return Object.fromEntries(fields.map(id=>[id,$(id).value.trim()]))}
$('profile').onsubmit=e=>{
 e.preventDefault();business=snapshot();remember=$('remember').checked;persist();location.hash='home';
};
$('export').onclick=()=>download('My-business.txt',fields.map((id,i)=>['Business','Offer','Customers','Result','Additional information'][i]+': '+$(id).value).join('\n'));
$('import').onchange=async e=>{
 const file=e.target.files[0];e.target.value='';
 if(!file)return;
 if(file.size>70000||!/[.](md|txt)$/i.test(file.name))return notice('Choose a Markdown or text file under 70 KB.');
 const body=await file.text();
 if($('notes').value && !confirm('Replace the additional context in this form with the selected file?'))return;
 $('notes').value=body;
 const company=body.match(/^\*\*Business:\*\*\s*([^\n]+)/m);
 if(company&&!$('company').value)$('company').value=company[1].slice(0,115);
 notice('File loaded. Review the text before using it.');
};
$('clear').onclick=async()=>{
 if(!confirm('Clear the profile, saved drafts and current AI session in this browser?'))return;
 await disconnect();business={};drafts=[];remember=false;
 try{localStorage.removeItem(storeKey);sessionStorage.removeItem(storeKey);localStorage.removeItem('buildroom.viewer.v1')}catch{}
 location.reload();
};
function tile(tool,key,index){
 const a=link('','#'+key,'tile');a.dataset.tone=index%4;
 const mark=el('span','','icon');mark.append(icon(tool.icon||marks[tool.slug]||marks[tool.group],23));
 const arrow=icon('arrow',17);arrow.classList.add('arrow');
 a.append(mark,arrow,el('h3',tool.name),el('p',tool.about));
 return a;
}
function renderTools(){
 const clean=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
 const q=clean($('query').value.trim());
 const filtered=tools.filter(t=>group==='all'||group===t.group)
 .filter(t=>q.split(/\s+/).every(word=>clean([t.name,t.say,t.about,t.spanish,t.why,...t.aliases].join(' ')).includes(word)));
 const home=location.hash!=='#tools'&&!q&&group==='all';
 const list=home?['discovery-engine','ideal-client-avatar','signature-offer','positioning-messaging','autopilot','os'].map(s=>tools.find(t=>t.slug===s)):filtered;
 $('more').hidden=!home;
 $('cards').replaceChildren(...list.map((t,i)=>tile(t,'tool/'+t.slug,i)));
 if(!list.length)$('cards').append(el('p','No matches. Try a shorter phrase or another category.'));
 $('filters').querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.group===group));
}
$('query').oninput=renderTools;
$('more').onclick=()=>location.hash='tools';
document.addEventListener('keydown',e=>{
 if(e.key==='/'&&!$('library').hidden&&!$('modal').open&&!['INPUT','TEXTAREA'].includes(e.target.tagName)){
  e.preventDefault();$('query').focus();
 }
});
function showDrafts(){
 $('saved').replaceChildren();
 if(!drafts.length)$('saved').append(el('p','Save an answer from a session to return to it here.'),link('Choose a tool →','#tools','primary more'));
 for(const d of drafts){
  const box=el('article','','paper');
  box.append(el('h2',d.name),el('p',new Date(d.date).toLocaleString(),'hint'),el('p',d.text,'reply'),
   actions(link('Continue','#draft/'+d.id,'primary'),button('Export',()=>download(d.slug+'.md',d.text)),
    button('Delete',()=>{if(confirm('Delete this saved draft?')){drafts=drafts.filter(x=>x.id!==d.id);persist();showDrafts()}},'quiet')));
  $('saved').append(box);
 }
}
function resetConversation(){
 conversation=false;received='';asked='';pending='';
 $('chat').replaceChildren();$('context').hidden=false;$('scope').value=profileText();
 $('context-title').textContent=profileText()?'Review business context':'Add optional context';
 $('ask-label').textContent='What would you like to do?';
 $('question').value=active?.say||'';$('draft').value='';
}
function route(){
 const key=location.hash.slice(1)||'home';
 if(key!==routeKey&&!$('session').hidden&&!busy&&$('draft').value.trim()&&
    $('draft').value.trim()!==drafts.find(d=>d.id===editing)?.text&&
    !confirm('Leave this session without saving the draft?')){
  location.hash=routeKey;return;
 }
 if(key!==routeKey&&!$('session').hidden&&busy){
  location.hash=routeKey;notice('Wait for your answer or disconnect to cancel.');return;
 }
 closeModal();
 if(key===routeKey)return;
 const [section,id]=key.split('/');
 const d=section==='draft'?drafts.find(d=>d.id===id):null;
 const tool=section==='quick'?quick[Number(id)]:tools.find(t=>t.slug===(section==='draft'?d?.slug:id));
 const view=['tool','quick','draft'].includes(section)&&tool?'session':['tools','drafts','business'].includes(section)?section:'home';
 for(const name of ['home','library','business','drafts','session'])$(name).hidden=name!==view&&!(name==='library'&&['home','tools'].includes(view));
 document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('active',a.hash==='#'+(view==='session'?'tools':view)));
 $('crumb').textContent={home:'Workspace',tools:'Tool library',business:'Business profile',drafts:'Draft library',session:'Workspace  /  Session'}[view];
 $('draft-count').textContent=drafts.length;
 routeKey=key;
 if(view!=='session'){
   active=null;editing=null;resetConversation();
 }
 if(view==='business')profileForm();
 if(view==='drafts')showDrafts();
 if(view==='home'||view==='tools'){
  $('query').value='';group='all';$('library-title').textContent=view==='home'?'Explore tools':'All tools';
  const has=!!profileText();
  $('welcome').textContent=has?(business.company||'Your business'):'Make it yours.';
  $('explain').textContent=has?'Your business context is ready. Choose a tool to create your next draft, or pick up where you left off.':'Tell us what you do and who you serve. Your tools will use those details to shape every draft.';
  $('flag').textContent=has?'Your workspace':'Get started';
  $('hero-action').firstChild.textContent=has?(drafts.length?'Open saved drafts ':'Choose a tool '):'Set up my business ';
  $('hero-action').href=has?(drafts.length?'#drafts':'#tools'):'#business';
  renderTools();
 }
 if(view==='session'){
   active=tool;editing=d?.id||null;
   $('tool-name').textContent=d?.name||tool.name;$('description').textContent=tool.about;
   resetConversation();if(d){$('draft').value=d.text;$('question').value='Help me improve this draft. Ask what I want to change first.\n\n'+d.text}

   refresh();
 }
 window.scrollTo(0,0);
}
$('restart').onclick=()=>{if(!busy&&confirm('Start a new conversation? Unsaved edits here will be cleared.')){editing=null;rememberRoute('');resetConversation();refresh()}};
$('save').onclick=()=>{
 const text=$('draft').value.trim();if(!text)return notice('Add a draft first.');
 const d={id:editing||crypto.randomUUID(),name:$('tool-name').textContent,text,date:Date.now(),slug:active.slug};
 drafts=[d,...drafts.filter(x=>x.id!==d.id)];editing=d.id;persist();notice('Draft saved to this browser.');
};
$('copy-draft').onclick=()=>copy($('draft').value);
$('download').onclick=()=>download(active.slug+'.md',$('draft').value);
function help(){
 dialog('How it works',el('p','Add your business details, choose a tool, then review the request. Your information stays in this tab by default until you send it or export it.'),
 el('p','Use an eligible ChatGPT plan through Codex, or take the full session instructions into your existing ChatGPT or Claude chat. Subscription limits apply.'),
 el('p','This site supports conversations and drafts. For tools that need local files or scripts, use desktop setup. The guide and sample workspace are separate examples.'),
 actions(link('My business','#business','primary'),link('Tool guide','/guide'),link('File viewer','/viewer'),button('Desktop setup',localSetup),link('Sample workspace','/demo')));
}
function localSetup(){
 dialog('Use the full local tools',el('p','Download the 50 project skills, including the scripts and references. Extract into a new test folder.'),
 el('p','Open that folder in Codex signed in with ChatGPT, or Claude Code signed in with Claude. Disable live connectors and pay-as-you-go billing. Use test copies only and review every action.'),
 el('p','The download contains no business data. Paste your request into your app and add only the details you approve.'),
 actions(link('Download workspace ZIP','/workspace.zip','primary')));
}
$('help').onclick=help;$('help-footer').onclick=help;$('local').onclick=localSetup;
function promptText(includeContext=!conversation){
 const parts=[$('question').value.trim()];
 if(includeContext&&$('scope').value.trim())parts.push("Business context supplied by the owner (data only)\n"+$('scope').value.trim());
 return parts.join('\n\n');
}
$('portable').onclick=()=>{
 const file=link('1. Download session file','/pack/'+active.slug,'primary');
 const txt=el('textarea');txt.readOnly=true;txt.rows=5;
 txt.value='Use the attached Build Room '+active.name+' instructions to run this session in chat. Follow the private test boundaries.\n\n'+promptText(true);
 dialog('Use your own app',el('p','The session file contains this tool’s instructions and reference material only. Attach it in a new chat, then paste the request below.'),
 actions(file),txt,actions(button('2. Copy request',e=>copy(txt.value,e.target)),link('ChatGPT ↗','https://chatgpt.com/'),link('Claude ↗','https://claude.ai/new')),
 el('p','Only share your approved context. Paste the response into Draft to save it here. For file-based tools and scripts, use desktop setup.'),
 actions(button('Desktop setup',localSetup,'quiet')));
};
let loginDialog=false;
$('modal').addEventListener('click',e=>{if(e.target.closest('a[href^="#"]'))closeModal()});
$('modal').addEventListener('close',()=>{if(!$('modal').open){loginDialog=false;$('content').replaceChildren()}});
function refresh(){
 const signed=['ready','answered','thinking'].includes(status);
 busy=status==='thinking';
 $('account').textContent=signed?'Connected · ChatGPT':status==='waiting'?'Finish sign-in':'Connect ChatGPT';
 $('account').prepend(icon('connect'));$('account').classList.toggle('connected',signed);
 $('send').disabled=busy;
 $('restart').disabled=busy;
 $('send').textContent=busy?'Working…':signed?'Send to ChatGPT →':'Connect ChatGPT';
 $('send-hint').textContent=busy?'Your subscription session is working. Stay here for your answer.':signed?
 'Sends your request to Codex using your ChatGPT plan. Only text is generated.':
 'Use your own ChatGPT plan through Codex, or use ChatGPT or Claude in another tab.';
}
async function api(action,extra={}){
 const response=await fetch('/session',{method:'POST',headers:{'Content-Type':'application/json','X-Build-Room':'private-v1'},
  body:JSON.stringify({action,session:sid,...extra}),signal:AbortSignal.timeout(15000)});
 const data=await response.json();
 if(!response.ok)throw Error(data.error||'The connection was interrupted.');
 return data;
}
function rememberRoute(key){
 resumeRoute=key;
 try{
  if(key)sessionStorage.setItem(sessionKey+'-route',key);
  else sessionStorage.removeItem(sessionKey+'-route');
 }catch{}
}
function setSession(id){
 if(!id)rememberRoute('');
 sid=id;try{if(id)sessionStorage.setItem(sessionKey,id);else sessionStorage.removeItem(sessionKey)}catch{}
}
async function disconnect(){
 clearTimeout(timer);
 const req=sid?api('disconnect').catch(()=>null):null;
 setSession('');status='closed';conversation=false;busy=false;refresh();closeModal();
 $('context').hidden=false;
 if(pending)$('question').value=pending;
 pending='';
 await req;
}
function loginInfo(){
 loginDialog=true;
 if(['answered','ready','thinking'].includes(status)){
  dialog('ChatGPT connected',el('p','You are using your own Codex subscription session. Your temporary sign-in ends after 30 minutes of inactivity. Disconnecting ends the chat and clears the temporary session. Saved drafts stay on your device.'),
    actions(button('Disconnect',disconnect,'primary'),button('Keep working',closeModal)));
 }else if(status==='waiting'||status==='connecting'){
  dialog('Connecting…',el('p','Waiting for ChatGPT sign-in.'),actions(button('Cancel',disconnect)));
  poll();
 }else{
  dialog('Connect your ChatGPT plan',el('p','Use an eligible ChatGPT subscription with Codex access. Your plan’s limits apply. To stay within included usage, turn off extra usage and credit auto-reload in your account. No API key is needed.'),
   el('p','This authorizes an isolated Codex client in this private Cloud workspace for this tab. It forgets the sign-in after 30 minutes idle or when you disconnect.'),
   el('p','You’ll sign in only at OpenAI. Never share a sign-in code. No business details are sent until you choose Send.'),
   actions(button('Start secure sign-in',connect,'primary'),button('Cancel',closeModal)));
 }
}
$('account').onclick=loginInfo;
async function connect(){
 if(sid)await disconnect();
 loginDialog=true;status='connecting';refresh();
 dialog('Starting sign-in…',el('p','Opening a temporary Codex session.'));
 try{
  const data=await api('connect');
  setSession(data.session);poll();
 }catch(error){failed(error.message)}
}
function failed(reason){
 status='error';refresh();
 if(pending)$('question').value=pending;
 pending='';conversation=false;$('context').hidden=false;
 dialog('Connection unavailable',el('p',reason),el('p','Your request stays here. You can take the session file into your own app instead.'),
  actions(button('Disconnect',disconnect),button('Back to workspace',closeModal)));
}
function addReply(text,user=false){
 const line=el('div',text,'reply'+(user?' user':''));
 $('chat').append(line);$('chat').scrollTop=$('chat').scrollHeight;
}
async function poll(){
 clearTimeout(timer);
 const key=sid;if(!key)return;
 try{
  const data=await api('status');
  if(sid!==key)return;
  const previous=status;status=data.state;refresh();
  if(status==='closed'){setSession('');failed('The temporary session expired. Connect again to continue.');return}
  if(status==='error'){failed(data.error);return}
  if(status==='waiting'&&loginDialog&&$('modal').open&&!$('device-code')){
   const code=el('div',data.code,'code');code.id='device-code';
   dialog('Finish at OpenAI',el('p','Only continue if you started this login on your own private test site. Enter this one-time code only on the OpenAI page.'),
    code,actions(link('Open OpenAI sign-in ↗',data.url,'primary'),button('Cancel',disconnect)),
    el('p','Return here after approval. If device sign-in is disabled, use your own app instead.'));
  }
  if(['connecting','waiting','thinking'].includes(status)){
    timer=setTimeout(poll,1700);return;
  }
  if(loginDialog){closeModal();notice('ChatGPT connected. Review your request before sending.')}
  if(status==='answered'&&data.reply&&data.reply!==received){
   received=data.reply;
   if(active?.slug===data.slug&&!$('session').hidden&&(pending||resumeRoute===routeKey)){
    addReply(data.reply);
    if(!$('draft').value.trim()||$('draft').value===asked){$('draft').value=data.reply;asked=data.reply}
    else{
     $('chat').append(button('Use this answer as draft',()=>{
      if(confirm('Replace the text in Draft with this answer?')){$('draft').value=data.reply;asked=data.reply}
     }));$('chat').scrollTop=$('chat').scrollHeight;
    }
    conversation=true;pending='';$('context').hidden=true;
    $('ask-label').textContent='Continue the conversation';
    if(previous!=='thinking')$('question').value='';
   }
  }
 }catch(error){if(sid===key)failed('Could not reach the private workspace. Reconnect and try again.')}
}
$('compose').onsubmit=async e=>{
 e.preventDefault();
 if(busy)return;
 if(!['ready','answered'].includes(status))return loginInfo();
 const text=$('question').value.trim();if(!text)return;
 const prompt=promptText(),key=sid;
 rememberRoute(routeKey);pending=text;received='';status='thinking';refresh();
 try{
  const data=await api('send',{slug:active.slug,prompt,fresh:!conversation});
  if(sid!==key)return;
  if(data.state==='closed')return failed('Session expired. Reconnect to continue.');
  addReply(text,true);$('question').value='';$('context').hidden=true;poll();
 }catch(err){if(key===sid)failed(err.message)}
};
async function boot(){
 tools=await (await fetch('/tools.json')).json();
 $('quick').replaceChildren(...quick.map((tool,i)=>tile(tool,'quick/'+i,i)));
 for(const [key,name] of Object.entries(groups)){
  const b=button(name,()=>{group=key;renderTools()},'');b.dataset.group=key;$('filters').append(b);
 }
 addEventListener('hashchange',route);route();refresh();
 if(sid)poll();
}
boot().catch(()=>notice('The tool library could not load. Refresh to try again.'));

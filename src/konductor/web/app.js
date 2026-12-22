"use strict";
const $=id=>document.getElementById(id);
let token="", chosen=null, current=null, tab="tasks";
const buttonIds=["execute","tick","pause","cancel","replay","submit","demo","refresh"];
function notify(msg){$("notice").textContent=msg||"";}
function tag(name,text,cls){const e=document.createElement(name);if(text!==undefined)e.textContent=String(text);if(cls)e.className=cls;return e}
function status(s){return tag("span",s,"status "+s)}
function action(text,fn,cls="subtle"){const b=tag("button",text,cls);b.addEventListener("click",()=>safe(fn));return b}
let busy=false;
async function safe(fn){if(busy)return;busy=true;try{notify("");await fn()}catch(e){notify(e.message||"Opération impossible.")}finally{busy=false}}
async function api(path,method="GET",body){
 const headers={"Authorization":"Bearer "+token};const opts={method,headers};
 if(body!==undefined){headers["Content-Type"]="application/json";opts.body=JSON.stringify(body)}
 const r=await fetch("/v2"+path,opts);
 if(!r.ok){let err={};try{err=await r.json()}catch{}throw Error(err.code||"Erreur HTTP "+r.status)}
 return r.headers.get("content-type")?.includes("application/json")?await r.json():r;
}
function setEnabled(connected){for(const id of buttonIds)$(id).disabled=!connected;for(const id of ["execute","tick","pause","cancel","replay"])$(id).disabled=!connected||!chosen}
function cmd(kind,payload){return {command_id:crypto.randomUUID(),schema_version:"2.0",type:kind,target_ref:{kind:"run",id:chosen,version:"2.0"},expected_sequence:current.sequence,payload}}
function budget(){return {model_input_tokens:24000,model_output_tokens:4000,model_calls:20,tool_calls:20,task_count:100,wall_ms:1800000,storage_bytes:10000000,max_fanout:16,max_depth:8,cost_micros:0,currency:"CAD"}}
const ref=(kind,id,version="2.0")=>({kind,id,version});
function table(head,rows){const t=tag("table");const tr=tag("tr");head.forEach(h=>tr.append(tag("th",h)));const thead=tag("thead");thead.appendChild(tr);t.append(thead);const body=tag("tbody");for(const row of rows){const r=tag("tr");for(const v of row){const cell=tag("td");if(v instanceof Node)cell.append(v);else cell.textContent=String(v??"—");r.append(cell)}body.append(r)}t.append(body);return t}
async function loadList(){const runs=await api("/runs");const el=$("runs");el.replaceChildren();for(const x of runs){const b=tag("button",undefined,"run-card "+(chosen===x.run_id?"selected":""));b.append(tag("strong",x.run_id.slice(0,17)),tag("small",x.updated_at),status(x.status));b.onclick=()=>safe(async()=>{chosen=x.run_id;await refresh()});el.append(b)}if(!runs.length)el.append(tag("p","Aucune mission. Créez-en une pour commencer.","muted"))}
async function refresh(){
 await loadList();setEnabled(true);if(!chosen)return;
 current=await api("/runs/"+chosen);const all=current.state.tasks;const effects=await api("/runs/"+chosen+"/effects");
 $("run-title").textContent=chosen;$("run-subtitle").textContent=current.state.manifest.workflow.id+" · "+current.state.manifest.workflow.version;
 $("run-status").replaceWith(Object.assign(status(current.status),{id:"run-status"}));$("metric-progress").textContent=all.filter(x=>x.status==="COMPLETED").length+" / "+all.length;$("metric-seq").textContent=current.sequence;
 $("metric-unknown").textContent=effects.filter(x=>x.status==="UNKNOWN"||x.status==="DISPATCHED").length;$("metric-calls").textContent=current.state.budgets.find(x=>x.unit==="model_calls")?.used??0;
 const ended=["SUCCEEDED","PARTIAL","FAILED","CANCELLED"].includes(current.status);for(const id of ["execute","tick","cancel"])$(id).disabled=ended;$("pause").disabled=current.status!=="READY";
 await renderPanel(effects);
}
async function renderPanel(effects){
 const panel=$("panel");panel.replaceChildren();if(!current)return;
 if(tab==="tasks"){panel.append(tag("h2","Étapes du workflow"));panel.append(table(["Nœud","Type","Dépendances","État","Tentatives"],current.state.tasks.map(t=>[t.node_id,t.kind,t.depends.join(", ")||"—",status(t.status),t.tries])))}
 if(tab==="timeline"){const rows=await api("/runs/"+chosen+"/events");panel.append(tag("h2","Journal des transitions"),table(["Séquence","Type","Date","Preuve"],rows.map(x=>[x.seq,x.event_type,x.ts,x.state_hash.slice(0,16)])))}
 if(tab==="reviews"){const aps=await api("/runs/"+chosen+"/approvals");panel.append(tag("h2","Approbations exactes"));if(!aps.length)panel.append(tag("p","Aucune approbation.","muted"));for(const a of aps){const c=tag("div",undefined,"approval-card");c.append(tag("strong",a.approval_id),status(a.status),tag("p","Outil : "+JSON.parse(a.binding).tool_ref.id+" · échéance "+a.expiry),tag("pre",JSON.stringify({binding:JSON.parse(a.binding),digest:a.digest},null,2)));if(a.status==="PENDING"){for(const verdict of ["APPROVE","REJECT"]){c.append(action(verdict==="APPROVE"?"Approuver cet effet":"Refuser",async()=>{if(!confirm("Confirmer cette décision pour ce digest exact ?"))return;await api("/approvals/"+a.approval_id+"/decisions","POST",cmd("RESOLVE_APPROVAL",{approval_ref:ref("approval",a.approval_id),operation_id:a.operation_id,digest:a.digest,decision:verdict,reason:"Décision opérateur"}));await refresh()},verdict==="APPROVE"?"":"danger"))}}panel.append(c)}}
 if(tab==="interrupts"){
   const rows=await api("/runs/"+chosen+"/interrupts");
   panel.append(tag("h2","Interruptions et décisions"));
   if(!rows.length)panel.append(tag("p","Aucune interruption.","muted"));
   for(const x of rows){
     const box=tag("div",undefined,"approval-card");box.append(tag("strong",x.kind+" · "+x.interrupt_id),status(x.status),tag("p","Échéance : "+x.expiry));
     const target=current.state.tasks.find(t=>t.task_id===x.target_id);
     if(target?.output?.question)box.append(tag("p",target.output.question));
     if(x.status==="OPEN"&&current.status==="WAITING"){
       if(x.kind==="PAUSE")box.append(action("Reprendre",async()=>{await api("/runs/"+chosen+"/commands","POST",cmd("RESUME_RUN",{interrupt_ref:ref("interrupt",x.interrupt_id),response_ref:ref("response","resume")}));await refresh()}));
       if(x.kind==="CLARIFICATION"&&target?.kind==="AGENT"){
         const input=tag("textarea");input.rows=3;input.maxLength=3000;input.placeholder="Réponse à la clarification";
         box.append(input,action("Envoyer la réponse",async()=>{
           if(!input.value.trim())throw Error("Une réponse est nécessaire.");
           const response=await api("/artifacts","POST",{name:"clarification.json",media_type:"application/json",content:JSON.stringify({answer:input.value,interrupt_id:x.interrupt_id})});
           await api("/runs/"+chosen+"/commands","POST",cmd("RESUME_RUN",{interrupt_ref:ref("interrupt",x.interrupt_id),response_ref:response}));await refresh();
         }));
       }
       if(x.kind==="CLARIFICATION"&&target?.kind!=="AGENT")for(const answer of ["APPROVE","REJECT"])box.append(action(answer==="APPROVE"?"Accepter la revue":"Refuser la revue",async()=>{
         if(!confirm("Confirmer la décision de revue ? Cette décision n’autorise aucun effet externe."))return;
         const response=await api("/artifacts","POST",{name:"review-decision.json",media_type:"application/json",content:JSON.stringify({decision:answer,interrupt_id:x.interrupt_id})});
         await api("/runs/"+chosen+"/commands","POST",cmd("RESUME_RUN",{interrupt_ref:ref("interrupt",x.interrupt_id),response_ref:response}));await refresh()
       },answer==="REJECT"?"danger":"subtle"));
     }
     panel.append(box);
   }
 }
 if(tab==="effects"){panel.append(tag("h2","Registre des effets"));panel.append(table(["Opération","État","Dispatch","Action"],effects.map(e=>[e.operation_id,status(e.status),e.dispatch_count,["UNKNOWN","DISPATCHED"].includes(e.status)?action("Réconcilier",async()=>{await api("/effects/"+e.operation_id+"/reconcile","POST",cmd("RECONCILE_EFFECT",{operation_id:e.operation_id,reason:"Réconciliation locale"}));await refresh()}):"—"])))}
 if(tab==="artifacts"){const rows=await api("/artifacts");panel.append(tag("h2","Artefacts accessibles"),table(["Identité","Version","État","Octets","Contenu"],rows.map(x=>[x.ref.id,x.ref.version,status(x.lifecycle),x.size_bytes,action("Télécharger",async()=>{const r=await api("/artifacts/"+x.ref.id+"/versions/"+x.ref.version);const b=await r.blob();const url=URL.createObjectURL(b);const a=tag("a");a.href=url;a.download=x.ref.id+".bin";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)})])))}
 if(tab==="plans"){
   const rows=await api("/runs/"+chosen+"/plans");
   panel.append(tag("h2","Révisions du plan"),table(["Révision","Empreinte","Étapes"],rows.map(r=>[r.revision,r.digest,r.workflow.nodes.length])));
   for(const r of rows){const d=tag("details");d.append(tag("summary","Plan "+r.revision),tag("pre",JSON.stringify(r.workflow,null,2)));panel.append(d)}
   if(current.status==="READY"){
     const label=tag("label","Delta JSON (nodes, replacements facultatif)");const edit=tag("textarea");edit.rows=8;edit.value=JSON.stringify({nodes:[{id:"extra-check",kind:"DETERMINISTIC",depends:["inventory"],config:{value:{checked:true}}}]},null,2);
     const rid=chosen,sequence=current.sequence;
     panel.append(label,edit,action("Soumettre une révision",async()=>{
       if(chosen!==rid||current.sequence!==sequence)throw Error("Séquence modifiée : actualisez la mission.");
       const delta=JSON.parse(edit.value);
       if(!confirm("Soumettre ce delta au noyau pour validation ?"))return;
       await api("/runs/"+rid+"/plan","POST",{...delta,expected_sequence:sequence});await refresh();
     }));
   }
 }
 if(tab==="proposals"){
   const rows=await api("/runs/"+chosen+"/proposals");
   panel.append(tag("h2","Propositions des agents"));
   if(!rows.length)panel.append(tag("p","Aucune proposition enregistrée.","muted"));
   for(const r of rows){const d=tag("details");d.append(tag("summary",r.record.kind+" · "+r.proposal_id),tag("pre",JSON.stringify({proposal:r.record,decision:r.decision},null,2)));panel.append(d)}
 }
 if(tab==="projection"){
   const projection=await api("/runs/"+chosen+"/matrix");
   panel.append(tag("h2","Projection de lecture"),tag("p","Watermark "+projection.watermark+" · retard "+projection.lag+" transition(s). Projection non autoritative."),tag("pre",JSON.stringify({status:projection.state?.status,watermark:projection.watermark,lag:projection.lag},null,2)));
 }
 if(tab==="budget"){panel.append(tag("h2","Budgets réservés et consommés"),table(["Unité","Limite","Réservé","Utilisé","Incertain"],current.state.budgets.map(b=>[b.unit,b.limit_value,b.reserved,b.used,b.uncertain])))}
 if(tab==="lineage"){const rows=await api("/runs/"+chosen+"/checkpoints");const children=await api("/runs/"+chosen+"/children");panel.append(tag("h2","Sous-runs"),table(["Tâche parente","Run enfant","Action"],children.map(x=>[x.parent_task_id,x.child_run_id,action("Ouvrir",async()=>{chosen=x.child_run_id;await refresh()})])));panel.append(tag("h2","Checkpoints"),table(["Séquence","Hash","Action"],rows.map(c=>[c.seq,c.state_hash.slice(0,20),action("Fork simulé",async()=>{const a=await api("/runs/"+chosen+"/forks","POST",cmd("FORK_SIMULATION",{checkpoint_ref:ref("checkpoint",c.checkpoint_id),simulation_profile_ref:ref("profile","local-sim")}));chosen=a.run_id;await refresh()})])))}
}
$("connect").onclick=()=>safe(async()=>{token=$("token").value;await api("/runs");$("token").value="";$("connection").textContent="Connecté";const state=await fetch("/health").then(x=>x.json());document.querySelector(".profile").firstChild.nextSibling.textContent=" "+state.profile+" ";await refresh()});
$("refresh").onclick=()=>safe(refresh);
$("submit").onclick=()=>safe(async()=>{const arr=[...$("files").files];if(!arr.length)throw Error("Sélectionnez au moins un document.");const refs=[];for(const f of arr){if(f.size>1000000)throw Error("Document trop volumineux.");refs.push(await api("/artifacts","POST",{content:await f.text(),media_type:"text/plain",name:f.name}))}const wf=$("workflow").value;const caps=[ref("capability","audit-docs")];if(["audit-docs","audit-docs-parallel"].includes(wf))caps.push(ref("capability","fake-export"));const payload={schema_version:"2.0",mission_id:crypto.randomUUID(),goal:$("goal").value,input_refs:refs,acceptance_ref:ref("acceptance","audit-local"),requested_budget:budget(),locales:{ui:"fr-CA",source:["fr-CA"],lexical:"fr-CA",production:"fr-CA"},requested_capabilities:caps,deadline:new Date(Date.now()+1800000).toISOString(),workflow_ref:ref("workflow",wf)};const a=await api("/runs","POST",{command_id:crypto.randomUUID(),schema_version:"2.0",type:"SUBMIT_MISSION",payload});chosen=a.run_id;await refresh()});
$("demo").onclick=()=>safe(async()=>{const a=await api("/demo","POST",{export:$("workflow").value!=="audit-docs-readonly",parallel:$("workflow").value==="audit-docs-parallel"});chosen=a.run_id;await refresh()});
$("execute").onclick=()=>safe(async()=>{await api("/runs/"+chosen+"/execute","POST",{});await refresh()});
$("tick").onclick=()=>safe(async()=>{await api("/runs/"+chosen+"/tick","POST",{});await refresh()});
$("pause").onclick=()=>safe(async()=>{const a=await api("/runs/"+chosen+"/commands","POST",cmd("REQUEST_PAUSE",{reason:"Pause opérateur"}));await refresh();notify("Mission mise en pause. Reprise disponible dans Interruptions.")});
$("cancel").onclick=()=>safe(async()=>{if(confirm("Annuler les nouveaux travaux ? Les effets déjà partis peuvent subsister.")){await api("/runs/"+chosen+"/commands","POST",cmd("CANCEL_RUN",{reason:"Annulation opérateur"}));await api("/runs/"+chosen+"/tick","POST",{});await refresh()}});
$("replay").onclick=()=>safe(async()=>{const r=await api("/runs/"+chosen+"/replay");$("details").classList.remove("hidden");$("replay-output").textContent=JSON.stringify({state_hash:r.state_hash,chain_hash:r.chain_hash,sequence:r.sequence,external_calls:r.external_calls},null,2)});
document.querySelectorAll("[data-tab]").forEach(b=>b.onclick=()=>safe(async()=>{tab=b.dataset.tab;document.querySelectorAll("[data-tab]").forEach(x=>x.classList.toggle("active",x===b));if(current)await renderPanel(await api("/runs/"+chosen+"/effects"))}));
setEnabled(false);

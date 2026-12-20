"use strict";
const $=id=>document.getElementById(id);
let role="ML Engineer",cv="",current=0,answers=[],reports=[],prompts=[],speech=null;
for(const name of Object.keys(roles))$("role").add(new Option(name,name));
for(let n=0;n<22;n++){
 const path=document.createElementNS("http://www.w3.org/2000/svg","path");
 const y=23+n*2;
 path.setAttribute("d","M-20 "+(y+28)+" Q110 "+(y-27)+" 240 "+(y+19)+" T480 "+(y-5)+" T710 "+(y+3));
 path.setAttribute("fill","none");path.setAttribute("stroke",n%3?"#b899ff":"#93d6fe");
 path.setAttribute("opacity",".35");path.setAttribute("stroke-width",".7");$("wave").append(path);
}
function stop(){
 window.speechSynthesis?.cancel();
 if(speech){const old=speech;speech=null;old.abort()}
 $("dictate").textContent="◉  Dictate";
}
function count(){
 const text=$("answer").value.trim();
 $("counter").textContent=(text?text.split(/\s+/).length:0)+" words";
}
function steps(){
 $("steps").replaceChildren();
 $("progress").textContent=reports.filter(Boolean).length+" / 5";
 prompts.forEach(([name],i)=>{
  const b=document.createElement("button"),num=document.createElement("span"),desc=document.createElement("strong");
  num.textContent=reports[i]?"✓":String(i+1);desc.textContent=name;desc.className="stepname";
  b.append(num,desc);b.setAttribute("aria-label",name);b.className=i===current?"active":"";
  b.onclick=()=>openStep(i);$("steps").append(b);
 })
}
function openStep(i){
 $("includeAnswers").checked=false;
 $("downloadStatus").textContent="";
 stop();current=i;$("summary").hidden=true;$("practice").hidden=false;
 $("topic").textContent="Question "+(i+1)+" / 5 · "+prompts[i][0];
 $("prompt").textContent=prompts[i][1];$("answer").value=answers[i]||"";
 $("notice").textContent="";$("feedback").hidden=true;count();steps();
 if(reports[i])showReport();
}
function fresh(){
 reports=Array(5).fill(null);answers=Array(5).fill("");prompts=questions(role,cv);
 $("resume").textContent=cv?"Edit résumé":"＋  Add résumé";
 $("hint").textContent=cv?analysis(cv):"Personalize questions with your skills.";
 openStep(0)
}
function reset(){if(!answers.some(Boolean)||confirm("Clear these answers and start again?"))fresh()}
$("restart").onclick=reset;$("again").onclick=reset;
$("role").onchange=()=>{
 if(answers.some(Boolean)&&!confirm("Switch roles and clear the current answers?")){$("role").value=role;return}
 role=$("role").value;fresh()
};
function analysis(text){
 const {match,gaps}=skills(role,text);
 return text.trim()?"Mentioned: "+(match.join(", ")||"none of these keywords")+". Not mentioned: "+(gaps.join(", ")||"none")+".":"";
}
$("resume").onclick=()=>{stop();$("text").value=cv;$("analysis").textContent=analysis(cv);$("file").value="";$("cv").showModal()};
$("text").oninput=()=>$("analysis").textContent=analysis($("text").value);
$("file").onchange=async()=>{
 const f=$("file").files[0];if(!f)return;
 try{
  if(f.size>50000||!f.name.toLowerCase().endsWith(".txt"))throw Error();
  const text=new TextDecoder("utf8",{fatal:true}).decode(await f.arrayBuffer());
  if(text.length>12000||text.includes("\0"))throw Error();
  $("text").value=text;$("text").oninput()
 }catch{$("analysis").textContent="Use a UTF-8 .txt file up to 50 KB and 12,000 characters. Previous text retained."}
};
$("cancel").onclick=()=>$("cv").close();
$("apply").onclick=()=>{cv=$("text").value.trim();$("cv").close();fresh()};
$("cv").onclose=()=>{$("text").value="";$("file").value=""};
$("answer").oninput=()=>{
 answers[current]=$("answer").value;reports[current]=null;$("feedback").hidden=true;
 $("notice").textContent="";count();steps();
};
function showReport(){
 const r=reports[current];$("feedback").hidden=false;$("score").textContent=r.hits+" / 4 cues";
 $("signals").replaceChildren();
 for(const [name,yes] of r.checks){
  const el=document.createElement("span");el.textContent=(yes?"✓ ":"+ ")+name;
  el.className=yes?"yes":"";$("signals").append(el)
 }
 $("tip").textContent=r.tip;$("next").textContent=reports.every(Boolean)?"Session recap →":"Next question →";
}
$("check").onclick=()=>{
 stop();const a=answers[current].trim();
 if(a.split(/\s+/).length<6||!/[a-z]/i.test(a)){$("notice").textContent="Write at least six words in English for useful feedback.";return}
 reports[current]=review(model,role,current,a);steps();showReport();
 $("feedback").scrollIntoView({block:"nearest"})
};
$("next").onclick=()=>{
 if(!reports.every(Boolean)){
  let i=(current+1)%5;while(reports[i])i=(i+1)%5;openStep(i);
  $("practice").scrollIntoView({block:"nearest"});return
 }
 stop();$("practice").hidden=true;$("summary").hidden=false;$("recap").replaceChildren();
 $("overall").textContent=reports.reduce((sum,r)=>sum+r.hits,0)+" of 20 practice cues detected. Revisit any question to refine your answer.";
 reports.forEach((r,i)=>{const p=document.createElement("p");p.textContent=prompts[i][0]+" ("+r.hits+"/4) — "+r.tip;$("recap").append(p)});
 $("target").textContent=sessionReport(role,prompts,reports).target;
 $("summary").scrollIntoView({block:"start"})
};
$("speak").onclick=()=>{
 stop();
 if(!window.speechSynthesis){$("notice").textContent="Audio playback is unavailable in this browser.";return}
 const utterance=new SpeechSynthesisUtterance(prompts[current][1]);utterance.lang="en-US";
 utterance.onerror=()=>{$("notice").textContent="Could not play audio. Read the question above."};
 window.speechSynthesis.speak(utterance)
};
const Recognition=window.SpeechRecognition||window.webkitSpeechRecognition;
$("dictate").onclick=()=>{
 if(speech){stop();return}
 if(!Recognition){$("notice").textContent="Dictation is unavailable in this browser. Type your answer instead.";return}
 $("permission").showModal()
};
$("no").onclick=()=>$("permission").close();
$("yes").onclick=()=>{
 $("permission").close();stop();
 try{
  const s=new Recognition();speech=s;s.lang="en-US";s.continuous=false;
  s.onresult=e=>{
   if(s!==speech)return;
   $("answer").value=($("answer").value+" "+e.results[0][0].transcript).trim().slice(0,4000);$("answer").oninput()
  };
  s.onerror=()=>{if(s===speech)$("notice").textContent="Could not transcribe audio. Check microphone access or type your answer."};
  s.onend=()=>{if(s===speech){speech=null;$("dictate").textContent="◉  Dictate"}};
  s.start();$("dictate").textContent="Stop recording"
 }catch{speech=null;$("notice").textContent="Dictation unavailable. Type your answer instead."}
};
$("download").onclick=()=>{
 if($("summary").hidden || !reports.every(Boolean))return;
 const include=$("includeAnswers").checked;
 const file=sessionReport(role,prompts,reports,include?answers:null);
 const link=document.createElement("a");
 try{
  const url=URL.createObjectURL(new Blob([file.text],{type:"text/plain;charset=utf-8"}));
  link.href=url;
  link.download="interview-coach-"+role.toLowerCase().replaceAll(" ","-")+".txt";
  document.body.append(link);
  setTimeout(()=>URL.revokeObjectURL(url),30000);
  link.click();
  $("downloadStatus").textContent=include?"Download requested with answers. Keep the file private.":"Download requested without answers.";
 }catch{
  $("downloadStatus").textContent="Download unavailable. You can copy the recap above.";
 }finally{
  link.remove();
  $("includeAnswers").checked=false;
 }
};
window.addEventListener("pagehide",stop);
fresh();

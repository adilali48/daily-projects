"use strict";
const roles = {
  "ML Engineer": {
    skills:["Python","SQL","scikit-learn","PyTorch","TensorFlow","Docker","MLOps","Pandas"],
    tech:"You have 99% accuracy on an imbalanced dataset. How would you check whether the model is useful?",
    concepts:[["class balance",/imbalanc|distribution|class balance|majority|rare class/i],["evaluation metrics",/precision|recall|f1|auc|confusion matrix/i],["unseen data",/holdout|held.out|validation|test set|unseen|test data/i],["cost of errors",/cost|false positive|false negative|business impact/i]],
    design:"A model performs well offline but poorly after release. Walk through your investigation.",
    probes:["drift","training data","monitor","rollback","skew","pipeline"]
  },
  "Python Developer":{
    skills:["Python","SQL","FastAPI","Django","Docker","pytest","Redis","Git"],
    tech:"A Python API gets slower as traffic grows. How would you find and fix the bottleneck?",
    concepts:[["measurement",/profile|profiling|metric|latency|trace|logs/i],["database",/query|queries|database|sql|index/i],["mitigation",/cach|async|pool|batch|optim/i],["verification",/test|p95|p99|benchmark|compare/i]],
    design:"How would you design a reliable background job that can safely be retried?",
    probes:["queue","retry","retries","idempot","backoff","monitor","duplicate"]
  },
  "Data Analyst":{
    skills:["SQL","Excel","Python","Tableau","Power BI","Pandas","Statistics","R"],
    tech:"A sales dashboard shows a sudden 20% drop. How would you investigate before reporting it?",
    concepts:[["data integrity",/missing|duplicates|quality|refresh|pipeline/i],["comparison period",/season|week|month|baseline|period/i],["segmentation",/segment|channel|product|region|cohort/i],["communication",/report|stakeholder|share|communicate/i]],
    design:"Two dashboards disagree on monthly revenue. How would you reconcile them?",
    probes:["definition","filter","timezone","refund","duplicate","join","currency"]
  },
  "Frontend Developer":{
    skills:["JavaScript","TypeScript","React","CSS","HTML","Git","Accessibility","Testing"],
    tech:"A page is slow on mobile. How would you diagnose it and verify improvements?",
    concepts:[["measurement",/lighthouse|devtools|profile|metric|trace/i],["assets",/image|bundle|font|script/i],["optimization",/lazy|compress|split|cach/i],["verification",/test|compare|lcp|inp|vitals/i]],
    design:"How would you make a custom dialog usable by keyboard and screen reader users?",
    probes:["focus","escape","keyboard","aria","label","tab","screen reader"]
  }
};
function classify(net,text){
  const words=text.toLowerCase().match(/[a-z]+/g)||[];
  const tokens=words.concat(words.slice(1).map((w,i)=>words[i]+" "+w));
  const counts=new Map();
  for(const key of tokens)if(Object.hasOwn(net.features,key))counts.set(key,(counts.get(key)||0)+1);
  if(!counts.size)return "other";
  let norm=0;
  for(const [k,n] of counts)norm+=(net.features[k][0]*n)**2;
  const z=net.bias.slice();
  for(const [k,n] of counts){
    const f=net.features[k];
    z.forEach((v,j)=>{z[j]=v+f[j+1]*n*f[0]/Math.sqrt(norm)});
  }
  return net.labels[z.indexOf(Math.max(...z))];
}
function skills(role,text){
  const keys=roles[role].skills;
  const words=" "+text.toLowerCase().replace(/[^a-z0-9]+/g," ")+" ";
  const match=keys.filter(k=>words.includes(" "+k.toLowerCase().replace("-"," ")+" ")||
    (k==="scikit-learn"&&words.includes(" sklearn ")));
  return {match,gaps:keys.filter(k=>!match.includes(k))};
}
function questions(role,cv){
  const config=roles[role], {match,gaps}=skills(role,cv);
  const subject=match[0]?" using "+match[0]:"";
  return [
    ["Experience","Tell me about a project"+subject+" you’re proud of. What did you personally contribute?"],
    ["Technical",config.tech],
    ["Problem solving",config.design],
    ["Teamwork","Tell me about a disagreement with a teammate. What did you do, and what changed afterwards?"],
    ["Reflection",cv&&gaps.length?"How would you build your skills in "+gaps[0]+" for this role? Give a concrete plan.":"What would you learn first in this role, and how would you know you were making progress?"]
  ];
}
function review(net,role,index,answer){
  const words=answer.trim().split(/\s+/).length;
  const parts=answer.split(/[.!?;\n]+/).filter(s=>s.trim());
  const labels=parts.map(s=>classify(net,s));
  const config=roles[role];
  let checks=[];
  if(index===0||index===3){
    checks=[
      ["Context",labels.includes("context"),"Start with the problem, your role and the constraint you faced."],
      ["Your action",labels.includes("action"),"Describe a specific step you took and explain why you chose it."],
      ["Outcome",labels.includes("result"),"Explain what changed after your action. Use a real outcome or lesson."],
      ["Concrete detail",/\d|because|instead|for example/i.test(answer),"Add a true measurement, example or reason behind your decision."]
    ];
  }else if(index===1){
    checks=config.concepts.map(([name,pattern])=>[name,pattern.test(answer),"Explain how you would address "+name+" in this scenario."]);
  }else if(index===2){
    const found=config.probes.filter(k=>answer.toLowerCase().includes(k));
    checks=[["Relevant terms",found.length>=2,"Explore two relevant ideas, such as "+config.probes.slice(0,3).join(", ")+"."],
    ["Sequence",/first|then|next|finally|before|after/i.test(answer),"Walk through the steps in order."],
    ["Reasoning",/because|trade.off|risk|instead|avoid|so that/i.test(answer),"Explain a trade-off or risk behind one decision."],
    ["Verification",/verify|test|monitor|check|measure|validate|confirm/i.test(answer),"Finish with how you would verify the result."]];
  }else{
    checks=[["Learning goal",/learn|skill|improve|focus|practice/i.test(answer),"Name the skill you would work on."],
    ["Practice",/build|project|course|practice|prototype|implement/i.test(answer),"Describe a small project you could complete."],
    ["Timeline",/week|day|month|hour|deadline/i.test(answer),"Give a realistic time frame."],
    ["Evidence",/measure|feedback|test|review|demo|benchmark/i.test(answer),"Say how you would measure progress."]];
  }
  return {words,checks,hits:checks.filter(c=>c[1]).length,tip:checks.find(c=>!c[1])?.[2]||"Try a shorter version that keeps the strongest example. Check technical claims yourself."};
}

function sessionReport(role, prompts, reports, answers = null) {
  if (!Object.hasOwn(roles, role) || prompts.length !== 5 || reports.length !== 5 ||
      reports.includes(null) || reports.includes(undefined)) {
    throw new Error("Finish all five questions first.");
  }
  const total = reports.reduce((sum, r) => sum + r.hits, 0);
  const focus = reports.reduce((best, r, i) => r.hits < reports[best].hits ? i : best, 0);
  const target = total === 20
    ? "Try a new role or repeat the session with different examples."
    : prompts[focus][0] + " — " + reports[focus].tip;
  const lines = [
    "AI Interview Coach", role, total + " of 20 practice cues detected",
    "Practice feedback only. Technical correctness is not assessed.",
    "", "Next practice", target
  ];
  reports.forEach((r, i) => {
    const [topic, question] = prompts[i];
    lines.push("", (i + 1) + ". " + topic + " (" + r.hits + "/4)", question);
    if (answers !== null) {
      const quoted = answers[i].trim().split(/\r\n?|\n/).map(s => "  > " + s);
      lines.push("Your answer", ...quoted);
    }
    for (const [name, found] of r.checks) {
      lines.push((found ? "[x] " : "[ ] ") + name);
    }
    lines.push(r.tip);
  });
  return {target, text: lines.join("\n") + "\n"};
}
if(typeof module!=="undefined")module.exports={classify,review,roles,questions,skills,sessionReport};

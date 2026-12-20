const assert = require("node:assert/strict");
const test = require("node:test");
const {questions,roles,skills,review,classify}=require("./dist/coach.js");
const empty={features:{},labels:["other"],bias:[0]};
test("role-specific interviews",()=>{
  for(const role of Object.keys(roles)){
    const q=questions(role,"");
    assert.equal(new Set(q.map(x=>x[1])).size,5);
    for(let i=0;i<5;i++)assert.equal(review(empty,role,i,"").hits,0)
  }
});
test("skill matching respects boundaries",()=>{
 assert.deepEqual(skills("Data Analyst","Reporting in Python and SQL").match,["SQL","Python"]);
 assert.ok(skills("ML Engineer","SKLEARN").match.includes("scikit-learn"));
 assert.deepEqual(skills("ML Engineer","NoSQL PyTorchX").match,[])
});
test("no raw resume interpolation",()=>{
 const q=questions("ML Engineer","<img src=x> jane@example.test Python");
 assert.match(q[0][1],/Python/);assert.doesNotMatch(JSON.stringify(q),/img|jane/);
});
test("technical cues",()=>assert.equal(review(empty,"ML Engineer",1,"class balance, precision, validation, business impact").hits,4));
test("no vocabulary match",()=>assert.equal(classify(empty,"constructor __proto__"),"other"));
test("partial answers get suggestions",()=>assert.match(review(empty,"Frontend Developer",1,"I would use a tool").tip,/measurement/));

const {sessionReport}=require("./dist/coach.js");
const role="Python Developer";
const prompts=questions(role,"Python SQL private-cv@example.test");
const answers=Array(5).fill("private-answer\r\n<script>example</script> café");
function fixtures(hits){
 return hits.map((n,i)=>({hits:n,tip:"Tip "+i,checks:Array.from({length:4},(_,j)=>["Cue "+j,j<n])}));
}
test("report excludes answers and raw résumé by default",()=>{
 const {text}=sessionReport(role,prompts,fixtures([4,2,3,1,4]));
 assert.ok(text.includes("14 of 20"));
 assert.doesNotMatch(text,/private-answer|private-cv/);
 for(const [,question] of prompts)assert.ok(text.includes(question));
 assert.equal(text.match(/\[x\]/g).length,14);
 assert.equal(text.match(/\[ \]/g).length,6);
});
test("explicit answer export quotes each line and preserves Unicode",()=>{
 const {text}=sessionReport(role,prompts,fixtures([2,2,2,2,2]),answers);
 assert.equal(text.match(/private-answer/g).length,5);
 assert.ok(text.includes("  > private-answer\n  > <script>example</script> café"));
 assert.doesNotMatch(text,/private-cv/);
});
test("focus picks first minimum and handles full marks",()=>{
 assert.equal(sessionReport(role,prompts,fixtures([3,1,2,1,4])).target,"Technical — Tip 1");
 assert.match(sessionReport(role,prompts,fixtures([4,4,4,4,4])).target,/new role/);
});
test("incomplete or edited sessions cannot export",()=>{
 assert.throws(()=>sessionReport(role,prompts,[]));
 assert.throws(()=>sessionReport(role,prompts,[...fixtures([1,1,1,1]),null]));
});

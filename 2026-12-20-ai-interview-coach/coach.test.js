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

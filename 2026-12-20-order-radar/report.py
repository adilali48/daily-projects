"""Build a portable report from the synthetic experiment only."""
import json


def render(data):
    payload = json.dumps(data, separators=(",", ":")).replace("<", r"\u003c")
    return TEMPLATE.replace("__DATA__", payload)


TEMPLATE = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Order Radar | Review simulator</title>
<style>
*{box-sizing:border-box}body{background:#f3f5f8;color:#162342;font:16px/1.5 system-ui;margin:0}
main{max-width:1100px;padding:28px 4%;margin:auto}header,.row{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
header{font-weight:750;font-size:22px;padding-bottom:24px}small{font:600 13px system-ui;color:#586881}
section,article{background:white;border:1px solid #dce2ea;border-radius:18px;padding:22px;margin-bottom:18px}
section{background:#102241;color:#fff;padding:30px}section small{color:#a4dedb}
h1,h2,p{margin:0 0 10px}h1{font-size:clamp(24px,4vw,36px);letter-spacing:-1px}h2{font-size:20px}
p{font-size:15px;color:#536580}section p{color:#c3cfe0}
input{width:100%;accent-color:#56dfbe;margin:22px 0}output{font:bold 28px monospace;color:#64ebc7}
#cards{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}
b{display:block;font-size:30px}table{width:100%;border-collapse:collapse;white-space:nowrap;text-align:left}
td,th{padding:12px;border-bottom:1px solid #e8ecf2}th{font-size:13px;color:#566783}
.scroll{overflow:auto}button{cursor:pointer;background:#eaf0fc;color:#154898;border:0;padding:10px 15px;border-radius:8px;font-weight:bold}
button:disabled{opacity:.4}figure{display:flex;align-items:end;gap:5px;height:92px;margin:18px 0 8px}
i{flex:1;background:#8195b2;border-radius:4px 4px 0 0}i.on{background:#55dfbd}
#pager{margin-top:14px}#models tr:last-child{background:#edfaf7}
@media(max-width:680px){#cards{grid-template-columns:1fr 1fr}article,section{padding:15px}b{font-size:24px}}
</style><main><header>◎ Order Radar <small>ML LAB / SYNTHETIC DATA</small></header>
<section><small>REVIEW SIMULATOR</small><h1>How many orders can you review?</h1>
<p>Ranked by estimated risk. Each bar shows the flagged share of the next 30 orders. Green bars are in your queue.</p>
<figure id="bars"></figure><div class="row"><label for="budget">Review budget</label><output id="pct"></output></div>
<input type="range" min="1" max="10" step="0.5" value="5" id="budget"><p id="summary"></p></section>
<div id="cards"></div>
<article><div class="row"><h2>Review queue</h2><small id="page"></small></div>
<p>Score drop when one input is reset to its training median. This describes sensitivity, not causation.</p>
<div class="scroll"><table><thead><tr><th>Order</th><th>Risk</th><th>Strongest input</th><th>Score drop</th><th>Actual label</th></tr></thead><tbody id="queue"></tbody></table></div>
<div class="row" id="pager"><button id="prev">← Previous</button><button id="next">Next →</button></div></article>
<article><h2>Model comparison</h2><p>Fixed test set of 6,000 orders. Higher average precision and AUROC are better. Lower Brier scores are better.</p>
<div class="scroll"><table><thead><tr><th>Model</th><th>Avg precision</th><th>AUROC</th><th>Brier</th><th>Hits at 5%</th></tr></thead><tbody id="models"></tbody></table></div></article>
<article><h2>What changed over time?</h2><p id="shift"></p><p id="fixed"></p></article>
<p>Educational simulation only. All predictions are precomputed. The dashboard runs offline.</p></main>
<script>
const d=__DATA__, $=id=>document.getElementById(id), pct=x=>(100*x).toFixed(1)+'%';
let start=0;
function line(id,cells){
 const tr=$(id).insertRow();for(const value of cells)tr.insertCell().textContent=value
}
for(const [name,m] of Object.entries(d.metrics))line('models',[name,m.AP.toFixed(4),m.AUROC.toFixed(4),m.Brier.toFixed(4),m.hits]);
const [feature,psi]=Object.entries(d.drift).sort((a,b)=>b[1]-a[1])[0];
$('shift').textContent=feature+' had the largest distribution shift (PSI '+psi.toFixed(3)+').';
$('fixed').textContent='A threshold of '+pct(d.threshold)+' selected 5% of validation orders. It selected '+d.alerts+' test orders ('+pct(d.alerts/d.n)+') and found '+d.threshold_hits+' flagged cases. A fixed threshold can exceed the review budget.';
function draw(){
 const k=Math.round(d.n*Number($('budget').value)/100), rows=d.rows.slice(0,k);
 const hits=rows.filter(x=>x.label).length;
 $('pct').textContent=pct(k/d.n);
 $('summary').textContent='Reviewing '+k+' of '+d.n+' orders catches '+hits+' of '+d.positives+' flagged cases.';
 $('bars').replaceChildren();
 for(let j=0;j<d.rows.length;j+=30){
 const rate=d.rows.slice(j,j+30).filter(x=>x.label).length/30;
 const el=document.createElement('i');el.className=j<k?'on':'';
 el.style.height=Math.max(2,rate*100)+'%';el.title='Rank '+(j+1)+'–'+(j+30)+' · '+pct(rate);$('bars').append(el)}
 $('cards').replaceChildren();
 for(const [name,value] of [['Precision',pct(hits/k)],['Recall',pct(hits/d.positives)],['False alerts',k-hits],['Missed cases',d.positives-hits]]){
 const a=document.createElement('article'),b=document.createElement('b');b.textContent=value;a.append(name,b);$('cards').append(a)}
 $('queue').replaceChildren();for(const o of rows.slice(start,start+5))line('queue',['#'+o.order,pct(o.score),o.factor+(o.delta?' · '+o.value:''),(100*o.delta).toFixed(1)+' pp',o.label?'Flagged':'Normal']);
 $('page').textContent=(start+1)+'–'+(start+5)+' of '+k;
 $('prev').disabled=start===0;$('next').disabled=start+5>=k
}
$('budget').oninput=()=>{start=0;draw()};$('next').onclick=()=>{start+=5;draw()};$('prev').onclick=()=>{start-=5;draw()};draw()
</script></html>"""

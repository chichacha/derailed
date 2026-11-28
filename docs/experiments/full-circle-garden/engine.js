
"use strict";
(()=>{
const $=id=>document.getElementById(id);

const tabButtons=Array.from(document.querySelectorAll(".composer-tabs [role=tab]"));
function activateTab(id,focus=false){
 for(const b of tabButtons){
  const active=b.dataset.tab===id;
  b.setAttribute("aria-selected",String(active));
  b.tabIndex=active?0:-1;
  $("pane-"+b.dataset.tab).hidden=!active;
  if(active&&focus)b.focus();
 }
 $("composerBody").scrollTop=0;
}
tabButtons.forEach((b,i)=>{
 b.addEventListener("click",()=>activateTab(b.dataset.tab));
 b.addEventListener("keydown",e=>{
  let next=i;
  if(e.key==="ArrowRight"||e.key==="ArrowDown")next=(i+1)%tabButtons.length;
  else if(e.key==="ArrowLeft"||e.key==="ArrowUp")next=(i-1+tabButtons.length)%tabButtons.length;
  else if(e.key==="Home")next=0;
  else if(e.key==="End")next=tabButtons.length-1;
  else return;
  e.preventDefault();activateTab(tabButtons[next].dataset.tab,true);
 });
});
$("motionShortcut").addEventListener("click",()=>{
 activateTab("motion",true);
 // On narrow screens, reveal the active settings without displacing the sticky art.
 if(window.matchMedia("(max-width:840px)").matches)$("composerBody").scrollIntoView({block:"nearest"});
});

const NS="http://www.w3.org/2000/svg",R=350,C=400,MAX=2400;
const GOLDEN=360/(((1+Math.sqrt(5))/2)**2);
const worlds=window.GardenWorlds;
let world=worlds.original,language="en",lastPreset="sunflower",customized=false,motionMessage="Ready to grow.";
let palettes=world.palettes,papers=world.papers,presets=world.presets,defaults=world.defaults;
const tr=s=>language==="ja"?(window.GardenLocales?.ja?.[s]||s):s;
const local=(en,ja)=>language==="ja"?ja:en;
const prime=new Uint8Array(MAX+1);prime.fill(1,2);for(let p=2;p*p<=MAX;p++)if(prime[p])for(let j=p*p;j<=MAX;j+=p)prime[j]=0;
const fib=new Set();for(let a=1,b=1;a<=MAX;[a,b]=[b,a+b])fib.add(a);
const numeric=["count","power","sides","size","opacity","modulus","bands","filterMod","filterRem","duration"];
const selectIds=["filter","shape","orientation","sizeMode","palette","colorMode","paper","guides"];
const checkIds=["reverse","annotation"];
let angle=GOLDEN,title="The Sunflower",progress=1,anim=null,raf=0,queued=0,cache=[],shapeKey="",custom=palettes.botanical.slice();
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
function svgNode(tag,attrs={},parent){const el=document.createElementNS(NS,tag);for(const [k,v] of Object.entries(attrs))el.setAttribute(k,String(v));if(parent)parent.append(el);return el;}
function readNum(id,fallback,min,max){const v=$(id).valueAsNumber;return clamp(Number.isFinite(v)?v:fallback,min,max);}
function getState(){
 const s={angle,title,progress,world:world.id,language,growthRule:$("growthRule").value||"normal"};for(const id of numeric)s[id]=+$(id).value;
 for(const id of selectIds)s[id]=$(id).value;for(const id of checkIds)s[id]=$(id).checked;
 s.filterMod=Math.round(readNum("filterMod",5,2,30));s.filterRem=Math.round(readNum("filterRem",0,0,s.filterMod-1));
 s.colors=(s.palette==="custom"?custom:palettes[s.palette]).slice();if(s.reverse)s.colors.reverse();return s;
}
function hexRGB(hex){const v=parseInt(hex.slice(1),16);return [(v>>16)&255,(v>>8)&255,v&255];}
function mix(a,b,t){const x=hexRGB(a),y=hexRGB(b);return "#"+x.map((v,i)=>Math.round(v+(y[i]-v)*t).toString(16).padStart(2,"0")).join("");}
function gradient(colors,t){const x=clamp(t,0,1)*(colors.length-1),i=Math.min(colors.length-2,Math.floor(x));return mix(colors[i],colors[i+1],x-i);}
function groupColor(colors,index,groups){return gradient(colors,index/(groups-1));}
function colorFor(n,t,r,s){
 const c=s.colors;switch(s.colorMode){
 case "radial":return gradient(c,r);
 case "index":return gradient(c,t);
 case "modulo":return groupColor(c,n%s.modulus,s.modulus);
 case "rings":return groupColor(c,Math.min(s.bands-1,Math.floor(r*s.bands)),s.bands);
 case "prime":return prime[n]?c[c.length-1]:c[0];
 default:return c[0];
 }
}
function included(n,s){switch(s.filter){case "prime":return !!prime[n];case "composite":return n>1&&!prime[n];case "fibonacci":return fib.has(n);case "square":return Number.isInteger(Math.sqrt(n));case "remainder":return n%s.filterMod===s.filterRem;default:return true;}}
function polygon(sides,inner=1){const count=inner===1?sides:sides*2;return Array.from({length:count},(_,i)=>{const a=i*2*Math.PI/count-Math.PI/2,r=inner!==1&&i%2?inner:1;return (i?"L":"M")+(Math.cos(a)*r).toFixed(5)+" "+(Math.sin(a)*r).toFixed(5);}).join(" ")+"Z";}
function shapePath(shape,sides){if(world.shapes[shape])return world.shapes[shape].path;switch(shape){
 case "circle":return "M-1 0A1 1 0 1 0 1 0A1 1 0 1 0 -1 0Z";
 case "ring":return "M-1 0A1 1 0 1 0 1 0A1 1 0 1 0 -1 0Z";
 case "triangle":return polygon(3);case "square":return "M-.78 -.78H.78V.78H-.78Z";
 case "diamond":return polygon(4);case "hexagon":return polygon(6);case "star":return polygon(5,.43);case "polygon":return polygon(sides);
 case "seed":return "M0 -1.25C.8 -1.25 .8 1.25 0 1.25S-.8 -1.25 0 -1.25Z";
 case "petal":return "M0 -1.35C1.05 -.65 .95 .55 0 1.35C-.95 .55 -1.05 -.65 0 -1.35Z";
 case "heart":return "M0 1.1C-2 -.12 -1.03 -1.55 0 -.72C1.03 -1.55 2 -.12 0 1.1Z";
 case "dash":return "M-.25 -1.4Q0 -1.55 .25 -1.4V1.4Q0 1.55 -.25 1.4Z";
 default:return polygon(5);
}}
const mixed=["circle","triangle","square","diamond","star","petal","hexagon"];
function markFor(n,s){return s.shape==="mixed"?(world.mixed||mixed)[n%(world.mixed||mixed).length]:s.shape;}
function setAngle(v){angle=clamp(v,0,360);$("angle").value=angle;$("angleExact").value=String(angle);}
function setProgress(v){progress=clamp(v,0,1);$("progress").value=Math.round(progress*1000);$("progressVal").value=Math.round(progress*100)+"%";}
function parseCustom(){
 const parts=$("customColors").value.split(/[,\s]+/).filter(Boolean);
 const valid=parts.length>=2&&parts.length<=12&&parts.every(x=>/^#[0-9a-f]{6}$/i.test(x));
 $("colorError").hidden=valid;$("customColors").setAttribute("aria-invalid",String(!valid));
 if(valid)custom=parts;else $("colorError").textContent=tr("Use 2–12 six-digit hex colors, for example #e4c67f, #82a89b. Keeping the last valid palette.");
}
function updateUI(s){
 for(const [id,v] of Object.entries({angleVal:s.angle.toFixed(3)+"°",countVal:s.count,powerVal:s.power.toFixed(2),sidesVal:s.sides,sizeVal:s.size.toFixed(2)+"×",opacityVal:s.opacity+"%",modVal:s.modulus,bandsVal:s.bands}))$(id).value=v;
 $("polygonField").hidden=s.shape!=="polygon";$("remainderFields").hidden=s.filter!=="remainder";$("modField").hidden=s.colorMode!=="modulo";$("bandsField").hidden=s.colorMode!=="rings";$("customColors").hidden=s.palette!=="custom";if(s.palette!=="custom")$("colorError").hidden=true;
 $("filterRem").max=s.filterMod-1;
 $("growthRuleField").hidden=world.id!=="upside-down";
 const lawNotes={normal:["r/R = tᵖ · original winding.","r/R = tᵖ · 元の巻き方。"],inward:["r/R = (1 − t)ᵖ · first seeds near the rim; last seed at the center.","r/R = (1 − t)ᵖ · 外周から中心へ。"],mirror:["r/R = tᵖ · θ = −nα · reflected winding.","r/R = tᵖ · θ = −nα · 反転した螺旋。"],inwardMirror:["r/R = (1 − t)ᵖ · θ = −nα · inward and reflected.","r/R = (1 − t)ᵖ · 中心へ向かう反転した螺旋。"]};
 $("growthRuleNote").textContent=local(...lawNotes[s.growthRule]);

 const displayed=s.colorMode==="modulo"?Array.from({length:s.modulus},(_,i)=>groupColor(s.colors,i,s.modulus)):s.colorMode==="rings"?Array.from({length:s.bands},(_,i)=>groupColor(s.colors,i,s.bands)):s.colors;
 $("swatches").replaceChildren(...displayed.map((c,i)=>{const el=document.createElement("i");el.style.background=c;el.title=(s.colorMode==="modulo"?tr("Remainder")+" "+i+" · ":"")+c;return el;}));
 $("gradient").style.background="linear-gradient(90deg,"+s.colors.join(",")+")";
 const notes={radial:"Color = interpolated palette at r/R. Smooth transitions from the center to the edge.",index:"Color = interpolated palette at n/N. Follows planting order, not physical radius.",modulo:"Color group = n mod "+s.modulus+". "+s.modulus+" evenly sampled colors repeat in index order.",rings:"Color band = floor((r/R) × "+s.bands+"), capped at the final band.",prime:"Prime-indexed seeds use the final palette color; all other seeds use the first.",solid:"Every mark uses the first palette color."};
 const jpNotes={radial:"色 = r/R に応じた補間。中心から外側へ滑らかに変化。",index:"色 = n/N に応じた補間。距離ではなく種の番号順。",modulo:"色のグループ = n mod "+s.modulus+"。"+s.modulus+" 色を番号順に繰り返す。",rings:"色帯 = floor((r/R) × "+s.bands+")。最外周は最後の色帯。",prime:"素数の種は配色の最後の色、その他は最初の色。",solid:"すべての種に最初の色を使用。"};
 $("colorNote").textContent=language==="ja"?jpNotes[s.colorMode]:notes[s.colorMode];$("artTitle").textContent=s.title;$("artMeta").textContent=s.angle.toFixed(3)+"° · p = "+s.power.toFixed(2)+(s.growthRule!=="normal"?" · "+tr(s.growthRule==="inward"?"Inward":s.growthRule==="mirror"?"Reflected":"Inward + reflected"):"");
}
function drawGuides(s,fg){
 const g=$("guideLayer");g.replaceChildren();
 if(s.guides==="none")return;
 for(const q of [.25,.5,.75,1])svgNode("circle",{cx:C,cy:C,r:R*q,fill:"none",stroke:fg,"stroke-opacity":.18,"stroke-width":1,"stroke-dasharray":"3 5"},g);
 if(s.guides==="axis")for(let i=0;i<12;i++){const a=i*Math.PI/6;svgNode("line",{x1:C,y1:C,x2:C+R*Math.cos(a),y2:C+R*Math.sin(a),stroke:fg,"stroke-opacity":.17,"stroke-width":1},g);}
}
function textNode(parent,x,y,text,attrs={}){const el=svgNode("text",{x,y,...attrs},parent);el.textContent=text;return el;}
function annotate(s,fg,n,visible){const g=$("annotationLayer");g.replaceChildren();if(!s.annotation)return;const attr={fill:fg,"font-family":"monospace","font-size":11,opacity:.8};textNode(g,22,27,"FULL CIRCLE / 02 · "+world.id.toUpperCase()+(s.growthRule!=="normal"?" · "+s.growthRule.toUpperCase():""),attr);textNode(g,778,778,s.angle.toFixed(3)+"° · "+n+"/"+s.count+" · "+visible+" MARKS",{"text-anchor":"end",...attr});}
// World geometry is explicit and independent of palette, motifs and language.
function geometryFor(n,s){
 const t=n/s.count, inward=s.growthRule==="inward"||s.growthRule==="inwardMirror";
 const reflected=s.growthRule==="mirror"||s.growthRule==="inwardMirror";
 const r=Math.pow(inward?1-t:t,s.power),a=(reflected?-1:1)*(n*s.angle%360)*Math.PI/180;
 return {t,r,a,x:C+R*r*Math.cos(a),y:C+R*r*Math.sin(a)};
}
function render(){
 const s=getState(),limit=Math.floor(s.count*progress+1e-8),[bg,fg]=papers[s.paper],layer=$("seedLayer");
 $("stage").style.background=bg;$("stage").style.color=fg;$("artBg").setAttribute("fill",bg);
 const key=world.id+":"+s.shape+":"+s.sides;if(key!==shapeKey){layer.replaceChildren();cache=[];shapeKey=key;}
 const radiusScale=R/Math.sqrt(s.count)*.72*s.size;
 let visible=0;
 for(let n=1;n<=limit;n++){
  if(!included(n,s))continue;
  const {t,r,a,x,y}=geometryFor(n,s);
  const rot=s.orientation==="fixed"?0:s.orientation==="tangent"?a*180/Math.PI:s.orientation==="twist"?(n*23)%360:a*180/Math.PI+90;
  const multiplier=s.sizeMode==="outward"?.35+1.15*r:s.sizeMode==="inward"?1.5-1.05*r:s.sizeMode==="alternate"?(n%2?.65:1.25):1;
  const scale=radiusScale*multiplier,kind=markFor(n,s),fill=colorFor(n,t,r,s);
  let el=cache[visible];if(!el){el=svgNode("path",{class:"seed"},layer);cache.push(el);}
  if(el.dataset.kind!==kind){el.setAttribute("d",shapePath(kind,s.sides));el.dataset.kind=kind;}
  el.setAttribute("transform","translate("+x.toFixed(3)+" "+y.toFixed(3)+") rotate("+rot.toFixed(3)+") scale("+scale.toFixed(3)+")");
  el.setAttribute("fill",kind==="ring"?"none":fill);el.setAttribute("stroke",kind==="ring"?fill:"none");el.setAttribute("stroke-width",.22);el.setAttribute("opacity",s.opacity/100);el.style.display="";
  visible++;
 }
 for(let i=visible;i<cache.length;i++)cache[i].style.display="none";
 drawGuides(s,fg);annotate(s,fg,limit,visible);
 $("statPlanted").textContent=limit.toLocaleString();$("statVisible").textContent=visible.toLocaleString();$("statAngle").textContent=s.angle.toFixed(3)+"°";
 $("stageNote").textContent=(s.growthRule==="normal"?"":tr(s.growthRule==="inward"?"Inward":s.growthRule==="mirror"?"Reflected":"Inward + reflected")+" · ")+(s.filter==="all"?tr("All indexed positions are visible."):local("Filtering "+s.filter+" · positions preserved within this law.","数を選択中 · この成長則での位置はそのまま。"));
 $("artSvgDesc").textContent=local("A mathematical garden at "+s.angle.toFixed(3)+" degrees, with "+visible+" visible marks out of "+limit+" revealed seed positions.","開度 "+s.angle.toFixed(3)+"°、配置した "+limit+" 個の種のうち "+visible+" 個を表示中。");
}
function refresh(){const s=getState();updateUI(s);render();}
function schedule(){if(!queued)queued=requestAnimationFrame(()=>{queued=0;refresh();});}
function setMotion(note){motionMessage=note;$("motionNote").textContent=tr(note);$("pause").disabled=!anim;$("pause").textContent=tr(anim&&anim.paused?"Resume":"Pause");}
function cancelMotion(note="Ready to grow."){if(raf)cancelAnimationFrame(raf);raf=0;anim=null;setMotion(note);}
function tick(now){
 if(!anim||anim.paused)return;if(anim.start===null)anim.start=now-anim.elapsed;
 const elapsed=Math.min(anim.duration,now-anim.start),t=elapsed/anim.duration;anim.elapsed=elapsed;
 if(now-anim.last>=32||t===1){
  anim.last=now;if(anim.kind==="growth"){setProgress(t);render();}else{setAngle(anim.from+(anim.to-anim.from)*t);$("angleVal").value=angle.toFixed(3)+"°";$("artMeta").textContent=angle.toFixed(3)+"° · p = "+(+$("power").value).toFixed(2)+($("growthRule").value!=="normal"?" · "+tr($("growthRule").value==="inward"?"Inward":$("growthRule").value==="mirror"?"Reflected":"Inward + reflected"):"");render();}
 }
 if(t>=1){cancelMotion("Animation complete.");return;}raf=requestAnimationFrame(tick);
}
function startMotion(kind,to){
 cancelMotion();if(kind==="growth"){setProgress(0);render();}
 else{setProgress(1);refresh();}
 anim={kind,from:angle,to,duration:+$("duration").value*1000,start:null,elapsed:0,last:-Infinity,paused:false};
 setMotion(kind==="growth"?"Growing…":"Morphing angle…");raf=requestAnimationFrame(tick);
}
function applyPreset(name){
 cancelMotion();lastPreset=name;customized=false;const s={...defaults,...presets[name]};title=s.title;setAngle(s.angle);setProgress(1);$("growthRule").value=presets[name].growthRule||"normal";
 for(const id of numeric)$(id).value=s[id];for(const id of selectIds)$(id).value=s[id];for(const id of checkIds)$(id).checked=s[id];$("morphTarget").value=138.2;
 $("presets").querySelectorAll("button").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.preset===name)));refresh();
}
function markCustom(){customized=true;title=world.customTitle;$("presets").querySelectorAll("button").forEach(b=>b.setAttribute("aria-pressed","false"));}
$("presets").querySelectorAll("button").forEach(b=>b.onclick=()=>applyPreset(b.dataset.preset));
$("anglePresets").querySelectorAll("button").forEach(b=>b.onclick=()=>{cancelMotion();markCustom();setAngle(b.dataset.angle==="golden"?GOLDEN:+b.dataset.angle);refresh();});
$("powerPresets").querySelectorAll("button").forEach(b=>b.onclick=()=>{cancelMotion();markCustom();$("power").value=b.dataset.power;refresh();});
$("angle").oninput=()=>{cancelMotion();markCustom();setAngle(+$("angle").value);schedule();};
$("angleExact").onchange=()=>{cancelMotion();markCustom();setAngle(readNum("angleExact",angle,0,360));refresh();};
for(const id of [...numeric,...selectIds,...checkIds].filter(id=>id!=="duration")){
 const el=$(id);el.addEventListener(id==="filterMod"||id==="filterRem"?"change":"input",()=>{
  cancelMotion();markCustom();if(id==="filterMod"||id==="filterRem"){const m=Math.round(readNum("filterMod",5,2,30));$("filterMod").value=m;$("filterRem").max=m-1;$("filterRem").value=Math.round(readNum("filterRem",0,0,m-1));}
  if(id==="palette"&&el.value==="custom")parseCustom();schedule();
 });
}
$("growthRule").onchange=()=>{cancelMotion();markCustom();refresh();};
$("customColors").oninput=()=>{cancelMotion();markCustom();parseCustom();schedule();};
$("progress").oninput=()=>{cancelMotion("Timeline scrubbed.");setProgress(+$("progress").value/1000);render();};
$("grow").onclick=()=>startMotion("growth");
$("morph").onclick=()=>{markCustom();const to=readNum("morphTarget",GOLDEN,0,360);$("morphTarget").value=to;startMotion("morph",to);};
$("goldenReturn").onclick=()=>{markCustom();startMotion("morph",GOLDEN);};
$("pause").onclick=()=>{if(!anim)return;if(anim.paused){anim.paused=false;anim.start=null;setMotion(anim.kind==="growth"?"Growing…":"Morphing angle…");raf=requestAnimationFrame(tick);}else{anim.paused=true;cancelAnimationFrame(raf);raf=0;setMotion("Paused.");}};
$("reset").onclick=()=>applyPreset("sunflower");
function download(blob,name){const url=URL.createObjectURL(blob),a=document.createElement("a");a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);$("exportStatus").textContent=local("Prepared "+name,"出力しました： "+name);}
function filename(ext){return "full-circle-02-"+world.id+"-"+angle.toFixed(3).replace(".","p")+"-"+getState().shape+"-"+Math.floor(getState().count*progress+1e-8)+"."+ext;}
function serialize(){render();const clone=$("art").cloneNode(true);clone.setAttribute("xmlns",NS);clone.setAttribute("width",800);clone.setAttribute("height",800);clone.querySelectorAll('[style*="display: none"]').forEach(el=>el.remove());return new XMLSerializer().serializeToString(clone);}
$("svgExport").onclick=()=>download(new Blob([serialize()],{type:"image/svg+xml;charset=utf-8"}),filename("svg"));
$("jsonExport").onclick=()=>download(new Blob([JSON.stringify({edition:2,model:"phyllotaxis",geometryVersion:2,...getState(),paperColors:papers[$("paper").value],worldShapes:world.shapes,mixedShapes:world.mixed||mixed,radius:R,revealedPositions:Math.floor(getState().count*progress+1e-8)},null,2)],{type:"application/json"}),filename("json"));
$("pngExport").onclick=()=>{const name=filename("png"),u=URL.createObjectURL(new Blob([serialize()],{type:"image/svg+xml;charset=utf-8"})),img=new Image();img.onload=()=>{try{const canvas=document.createElement("canvas");canvas.width=canvas.height=2400;canvas.getContext("2d").drawImage(img,0,0,2400,2400);canvas.toBlob(b=>{if(b)download(b,name);else $("exportStatus").textContent=tr("PNG encoding failed.");});}catch(e){$("exportStatus").textContent=local("PNG export failed: ","PNG 出力エラー： ")+e.message;}finally{URL.revokeObjectURL(u);}};img.onerror=()=>{URL.revokeObjectURL(u);$("exportStatus").textContent=tr("Could not render artwork for PNG export.");};img.src=u;};

const baseShapeOptions=Array.from($("shape").options).map(o=>({value:o.value,label:o.textContent}));
const staticTexts=[];
const walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
while(walker.nextNode()){
 const node=walker.currentNode, parent=node.parentElement;
 if(parent.closest("script,style,svg,#worldTitle,#worldKicker,#worldLede,#composerTitle,#presets,#palette,#paper,#shape,#worldSelect"))continue;
 const raw=node.nodeValue, key=raw.trim();
 if(key)staticTexts.push({node,raw,key});
}
const ariaTexts=Array.from(document.querySelectorAll("[aria-label]")).map(el=>({el,key:el.getAttribute("aria-label")}));
function setOptions(id,entries,selected){
 const el=$(id);el.replaceChildren(...entries.map(({value,label})=>{const o=document.createElement("option");o.value=value;o.textContent=label;return o;}));
 if(entries.some(o=>o.value===selected))el.value=selected;
}
function worldOptions(){
 setOptions("worldSelect",Object.values(worlds).map(w=>({value:w.id,label:w.label})),world.id);
}
function rebuildArtOptions(shape,palette,paper){
 setOptions("shape",[...baseShapeOptions.map(o=>({value:o.value,label:tr(o.label)})),...Object.entries(world.shapes).map(([value,obj])=>({value,label:obj.label}))],shape);
 setOptions("palette",[...Object.keys(palettes).map(value=>({value,label:world.paletteLabels[value]||value})),{value:"custom",label:tr("Custom hex palette")}],palette);
 setOptions("paper",Object.keys(papers).map(value=>({value,label:world.paperLabels[value]||value})),paper);
}
function updateLanguage(){
 language=$("languageSelect").value==="auto"?world.lang:$("languageSelect").value;
 document.documentElement.lang=language;
 for(const {node,raw,key} of staticTexts)node.nodeValue=raw.replace(key,tr(key));
 for(const {el,key} of ariaTexts)el.setAttribute("aria-label",tr(key));
 $("worldKicker").textContent=world.id==="original"?local(world.kicker,"数が描く、成長のかたち"):world.kicker;
 $("worldTitle").textContent=world.title;
 $("worldSubtitle").textContent=world.subtitle||"";
 $("worldSubtitle").hidden=!world.subtitle;
 $("worldLede").textContent=world.id==="original"?local(world.lede,"ひと粒の種、ひとつの角度。数の規則から生まれる庭を、螺旋がほどけるように育ててみよう。"):local(world.ledeEn||world.lede,world.lede);
 $("composerTitle").textContent=world.composer;
 $("reset").textContent=local("Reset to first garden","最初の庭に戻す");
 if(world.id==="original")$("composerTitle").textContent=local(world.composer,"ひらめきの種をまこう。");
 document.title=world.title+" · Parallel Gardens · DERAILED.";
 for(const b of $("presets").querySelectorAll("button")){
  const k=b.dataset.preset, p=presets[k];b.replaceChildren(document.createTextNode(p.title));
  const desc=document.createElement("span");desc.textContent=world.descriptions[k];b.append(desc);
 }
 rebuildArtOptions($("shape").value,$("palette").value,$("paper").value);
 setMotion(motionMessage);refresh();
}
function applyWorld(id,initial=false){
 const next=worlds[id];if(!next)return;
 const previous=getState(),p=next.presets[lastPreset]||next.presets.sunflower;
 cancelMotion(previous.growthRule!==(p.growthRule||"normal")?"World changed. Growth law transformed.":"World changed. Geometry preserved.");
 world=next;palettes=world.palettes;papers=world.papers;presets=world.presets;defaults=world.defaults;
 document.documentElement.dataset.world=world.id;
 for(const [k,v] of Object.entries(world.theme))document.documentElement.style.setProperty("--"+k,v);
 custom=Object.values(palettes)[0].slice();$("customColors").value=custom.join(", ");$("colorError").hidden=true;
 rebuildArtOptions(p.shape,p.palette,p.paper);
 title=customized?world.customTitle:p.title;
 // Preserve the base parameters and timeline; a destination may explicitly change the geometry law.
 $("growthRule").value=p.growthRule||"normal";
 if(!initial){const appearance={...defaults,...p};for(const id of ["orientation","sizeMode","colorMode","size","modulus","bands"])$(id).value=appearance[id];setProgress(previous.progress);}
 $("worldSelect").value=id;updateLanguage();
}
worldOptions();
$("worldSelect").onchange=()=>applyWorld($("worldSelect").value);
$("languageSelect").onchange=()=>updateLanguage();
$("surpriseWorld").onclick=()=>{const others=Object.keys(worlds).filter(id=>id!==world.id);if(others.length)applyWorld(others[Math.floor(Math.random()*others.length)]);};
applyPreset("sunflower");
applyWorld("original",true);
applyPreset("sunflower");

})();

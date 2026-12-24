/* 評価スケール共通の採点処理。採点内容は window.SCALE（各ページの #scale-def）に書く。
   入力は画面の中だけで扱い、保存も送信もしない（表示方法の好みだけ、このブラウザーに残す）。 */
(function(){
'use strict';
var D=window.SCALE,doc=document,root=doc.documentElement;
function $(q,r){return (r||doc).querySelector(q)}
function $$(q,r){return Array.prototype.slice.call((r||doc).querySelectorAll(q))}
function esc(s){return String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;')}
function half(s){return String(s==null?'':s).replace(/[０-９．＋／]/g,function(c){return String.fromCharCode(c.charCodeAt(0)-0xFEE0)}).replace(/[−－―‐]/g,'-').replace(/[，,\s]/g,'')}
function plain(s){return String(s==null?'':s).replace(/[～〜]/g,'-').replace(/\*\*/g,'')}
function round(x,d){var p=Math.pow(10,d==null?2:d);return Math.round((x+(x<0?-1e-9:1e-9))*p)/p}
var IT=D.items||[],EL=[],IX={},FX={},sel=[],hand=[],vis=[],quick=false,opened=-1,guard=0,snap=null,toastT=0,liveT=0,path=[];
IT.forEach(function(it,k){IX[it.id]=k;EL[k]=$('[data-k="'+k+'"]');sel[k]=-1;vis[k]=true;
  (it.f||[]).forEach(function(f){var e=$('#f-'+f.id);FX[f.id]={d:f,el:e,un:$('#u-'+f.id),box:e.parentNode.parentNode,er:$('#e-'+f.id),k:k}})});

/* 区分の見出しと、その中の項目 */
var GH=[];EL.forEach(function(e,k){var h=e&&e.previousElementSibling;if(h&&h.classList.contains('gh'))GH.push([h,[]]);if(GH.length)GH[GH.length-1][1].push(k)});

/* 値の読み取り */
function raw(id){var f=FX[id];return f?half(f.el.value):''}
function num(id){var f=FX[id],t,x;if(!f||f.d.type==='date')return null;t=raw(id);if(t===''||!/^[+-]?(\d+\.?\d*|\.\d+)$/.test(t))return null;x=Number(t);if(f.d.int&&x%1)return null;if(f.un)x=x*Number(f.un.value);if((f.d.min!=null&&x<f.d.min-1e-9)||(f.d.max!=null&&x>f.d.max+1e-9))return null;return x}
function day(id){var f=FX[id],m;if(!f)return null;m=/^(\d{4})-(\d\d)-(\d\d)$/.exec(f.el.value);return m?new Date(+m[1],+m[2]-1,+m[3]):null}
function fOk(f){return f.type==='date'?!!day(f.id):num(f.id)!==null}
var C={
  o:function(id){return sel[IX[id]]},
  s:function(id){var k=IX[id];return sel[k]<0||!vis[k]?null:IT[k].opts[sel[k]][0]},
  t:function(id){var k=IX[id];return sel[k]<0?'':IT[k].opts[sel[k]][1]},
  yes:function(id){var k=IX[id];return vis[k]&&sel[k]>=0&&!!IT[k].opts[sel[k]][0]},
  n:num,d:day,round:round,
  fix:function(x,d){return x==null||!isFinite(x)?'':round(x,d).toFixed(d)},
  sum:function(ids){var t=0,i,v;for(i=0;i<ids.length;i++){v=C.s(ids[i]);if(typeof v==='number')t+=v}return round(t)},
  has:function(ids){for(var i=0;i<ids.length;i++){var k=IX[ids[i]];if(!answered(k))return false}return true},
  band:function(x,list){for(var i=0;i<list.length;i++)if(x>=list[i][0]&&x<=list[i][1])return {label:list[i][2],tone:list[i][3],text:list[i][4]||'',i:i};return null}
};
if(D.fn)Object.keys(D.fn).forEach(function(p){C[p]=D.fn[p]});
function answered(k){var it=IT[k],i;if(it.opts)return sel[k]>=0;for(i=0;i<it.f.length;i++)if(!it.f[i].opt&&!fOk(it.f[i]))return false;return true}
function blank(it){return !it.opts&&it.f.every(function(f){return raw(f.id)===''})}
function optional(it){return it.opt||(!it.opts&&it.f.every(function(f){return f.opt}))}
function scored(it){return it.opts&&!it.seg&&!it.nc}
function nm(it){return (it.code?it.code+' ':'')+it.label}
function shortNm(it){return it.short||it.code||it.label}
/* まだ入っていないもの。数値だけの行は、足りない欄の名前を1つずつ数える */
function lack(it){return it.opts?[[nm(it),shortNm(it)]]:it.f.filter(function(f){return !f.opt&&!fOk(f)}).map(function(f){return [f.label,f.short||f.label]})}

/* 集計 */
function calc(){
  var R={total:0,un:[],miss:[],missS:[],missK:[],rows:[],warn:[],any:false,count:0,need:0,sc:0},k,it,s,c,p;
  for(k=0;k<IT.length;k++){it=IT[k];
    if(it.show){s=!!it.show(C);if(s!==vis[k]){vis[k]=s;EL[k].hidden=!s;if(!s){sel[k]=-1;paint(k)}}}
    if(!vis[k])continue;
    p=optional(it);if(!p)R.need++;else if(it.f&&blank(it))continue;
    if(!answered(k)){if(!p)lack(it).forEach(function(x){R.miss.push(x[0]);R.missS.push(x[1]);R.missK.push(k)});if(it.f&&it.f.some(function(f){return raw(f.id)!==''}))R.any=true;continue}
    R.any=true;if(!p)R.count++;
    if(scored(it)){R.sc++;s=it.opts[sel[k]][0];if(typeof s==='number')R.total+=s;else if(D.type==='sum')R.un.push(it)}
  }
  GH.forEach(function(g){g[0].hidden=!g[1].some(function(i){return vis[i]})});
  R.total=round(R.total);R.done=!R.miss.length;R.max=D.max;
  if(D.type==='pick'&&sel[0]>=0){it=IT[0].opts[sel[0]];R.value=(D.pre||'')+it[0];R.big='t';R.band=it[4]?{label:it[4][0],tone:it[4][1]}:null;R.mean=it[1]+(it[2]?'。'+it[2]:'')}
  if(D.subs&&R.any)D.subs.forEach(function(g){var m=0,ok=true;g[1].forEach(function(id){var i=IT[IX[id]],x=0;i.opts.forEach(function(o){if(typeof o[0]==='number'&&o[0]>x)x=o[0]});m+=x;if(sel[IX[id]]<0)ok=false});R.rows.push([g[0],C.sum(g[1])+' / '+m,ok?{}:{note:'途中'}])});
  R.mis=misOf();
  if(D.compute){c=D.compute(C,R)||{};for(p in c)if(Object.prototype.hasOwnProperty.call(c,p))R[p]=c[p]}
  if(R.mis.length)R.warn=['**値と選んだ答えが違います。** '+misText(R.mis)+'。どちらで採点するか、確かめてください。'].concat(R.warn||[]);
  if(R.band===undefined&&D.bands&&R.done&&D.type!=='pick')R.band=C.band(R.total,D.bands);
  return R;
}

/* 入力した値からの判定と、手で選んだ答えが違う項目 */
function tag(it,i){var o=it.opts[i];return it.yn||it.seg?'「'+o[1]+'」':o[0]+'点'}
function misOf(){var a=[];IT.forEach(function(it,k){var r;if(!it.auto||!vis[k]||sel[k]<0)return;r=it.auto(C);if(typeof r==='number'&&r>=0&&r!==sel[k])a.push({id:it.id,nm:nm(it),v:tag(it,r),s:tag(it,sel[k])})});return a}
function misText(a){return a.map(function(x){return x.nm+'（値からは'+x.v+'、選択は'+x.s+'）'}).join('、')}

/* 表示 */
/* 点の理由。値から決めた点で、選択肢の見出しでは入力と合わないときに、項目の why で書き分ける */
function ansOf(k){var it=IT[k],o=it.opts[sel[k]],w=it.auto&&it.why&&!hand[k]?it.why(C):'';return w||o[3]||o[1]}
function paint(k){
  var it=IT[k],e=EL[k],o=sel[k],a,s,bs;if(!e)return;
  bs=$$('[data-o]',e);bs.forEach(function(b){b.setAttribute('aria-pressed',String(+b.getAttribute('data-o')===o))});
  e.classList.toggle('done',answered(k));
  a=$('.ans',e);s=$('.sc',e);
  if(s)s.textContent=o>=0?it.opts[o][0]:'–';
  if(a)a.textContent=o>=0?ansOf(k)+(it.say&&it.say(C)?'（'+it.say(C)+'）':''):'';
  var c=$('.clr',e);if(c)c.hidden=o<0;
  var n=$('.nx',e);if(n)n.hidden=!answered(k);
}
function fieldCheck(id,soft){
  var f=FX[id],t=raw(id),bad=false,m='',u=f.d.unit||'';
  if(f.d.type==='date'||t===''){bad=false}
  else if(num(id)===null){bad=true;m=f.d.int&&/\./.test(t)?'整数で入力してください。':/^[+-]?(\d+\.?\d*|\.\d+)$/.test(t)?'入力できる範囲は '+f.d.min+'-'+f.d.max+(f.un?'（'+f.d.units[0][0]+'換算）':' '+u)+' です。値と単位を確かめてください。':'数字で入力してください。'}
  if(soft&&bad&&!f.box.classList.contains('bad'))return;
  f.box.classList.toggle('bad',bad);f.er.textContent=m;f.er.hidden=!bad;f.el.setAttribute('aria-invalid',String(bad));
}
function autoPick(k){
  var it=IT[k],r;if(!it.auto)return;
  r=it.auto(C);
  if(typeof r==='number'&&r>=0){sel[k]=r;hand[k]=false}
  else if(!hand[k])sel[k]=-1;
  autoNote(k);paint(k);
}
/* 値からの判定を項目の中に示す。横に並ぶボタンの項目は、選ばれたボタンで分かるので、違うときだけ示す */
function autoNote(k){
  var it=IT[k],a=$('.auto',EL[k]),r,m='',ng=true;if(!it.auto||!a)return;
  r=it.auto(C);
  if(typeof r==='string')m=r;
  else if(r!=null&&r>=0&&sel[k]>=0){if(r!==sel[k])m='入力した値からの判定は '+tag(it,r)+'、選んだのは '+tag(it,sel[k])+'です。';else{ng=false;if(!it.yn&&!it.seg)m='入力した値から '+tag(it,r)+' と判定しました。'}}
  a.hidden=!m;a.className='auto'+(ng?' ng':'');a.textContent=m;
}
var last=null;
function update(){
  var R=calc(),v=$('#rv'),u=$('#ru'),st=$('#rs'),mean=$('#rm'),n=R.miss.length,val,unit,html;last=R;
  if(D.type==='sum'){val=R.value!=null?String(R.value):R.sc?String(R.total):'–';unit=R.unit!=null?R.unit:'/ '+D.max+(D.unit||'点')}
  else{val=R.value!=null&&R.value!==''?String(R.value):'–';unit=R.unit||''}
  v.textContent=val;v.className=R.big||'';u.textContent=unit;
  if(R.band&&R.band.label){st.hidden=false;st.className='st t'+(R.band.tone||0);st.textContent=R.band.label}
  else if(D.type==='sum'&&R.any&&!R.done){st.hidden=false;st.className='st';st.textContent='途中（残り'+n+'項目）'}
  else st.hidden=true;
  mean.innerHTML=R.mean?rich(R.mean):R.band&&R.band.text?rich(R.band.text):R.any?'':esc(D.empty||(D.type==='calc'?'値を入れると、ここに結果が出ます。':'選ぶと、ここに結果が出ます。'));
  mean.hidden=!mean.innerHTML||!!(R.band&&R.band.label===R.mean);
  var left=$('#left');left.hidden=!(R.any&&n);
  if(R.any&&n)left.innerHTML='あと '+n+'項目：<button type="button" data-goto="'+R.missK[0]+'">'+esc(R.miss[0])+(n>1?' ほか':'')+'</button>';
  if(R.un.length)R.warn=R.warn.concat(['評価不能（UN）の '+R.un.map(nm).join('、')+' は合計に含めていません。理由も記録してください。']);
  $('#rows').innerHTML=R.rows.map(function(r){var o=r[2]||{};return '<div'+(o.lg?' class="lg"':'')+'><dt>'+esc(r[0])+'</dt><dd>'+(o.tag?'<span class="tg t'+(o.tone||0)+'">'+esc(r[1])+'</span>':esc(r[1]))+'</dd>'+(o.note?'<p class="nt">'+rich(o.note)+'</p>':'')+'</div>'}).join('');
  $('#rows').hidden=!R.rows.length;
  $('#warn').innerHTML=R.warn.map(function(w){return typeof w==='string'?'<li>'+rich(w)+'</li>':'<li class="'+w[0]+'">'+rich(w[1])+'</li>'}).join('');
  $('#warn').hidden=!R.warn.length;
  /* 目盛り */
  var mk=$('#mk'),x=typeof R.pos==='number'?R.pos:R.total;
  $$('#bands li').forEach(function(li,i){if(R.band&&(R.band.i===i))li.setAttribute('aria-current','true');else li.removeAttribute('aria-current')});
  if(mk){mk.hidden=!(R.sc||typeof R.pos==='number')||R.pos===false;if(D.bands){var lo=D.min||0,sp=D.step||1,N=(D.max-lo)/sp+1;mk.style.left=Math.max(0,Math.min(100,((x-lo)/sp+.5)/N*100))+'%'}}
  /* コピー文 */
  var ready=R.copyable!=null?R.copyable:R.any&&(D.type==='sum'&&R.sc>0||R.value!=null&&R.value!=='');
  $('#outb').hidden=!ready;R.ready=ready;
  if(window.ICSCopy)window.ICSCopy.set($('#txt'),ready?plain(text(R)):'');
  compare(R);next(R);
  /* 進み具合と下部表示 */
  var pg=$('#prog');if(pg)pg.textContent=R.count+' / '+R.need+'項目';
  $('#dv').textContent=val==='–'?(D.dock||D.name):(D.type==='sum'?val:(R.dock||val));$('#dv').className=(D.type==='sum'&&val!=='–')?'':'t';
  $('#du').textContent=D.type==='sum'&&val!=='–'?unit:'';
  $('#ds').textContent=R.band&&R.band.label?R.band.label:R.any&&n?'残り'+n+'項目':R.any?(R.dockSub||''):'未入力';
  var db=$('#db');db.textContent=ready&&R.done?'コピー':togo(R)?'未入力へ':'結果へ';db.className=ready&&R.done?'':'sub';
  var fb=$('#fillbox');if(fb)fb.hidden=!R.missK.some(function(k){return fillOpt(k)>=0});
  clearTimeout(liveT);liveT=setTimeout(function(){$('#live').textContent=R.any?D.name+' '+(val==='–'?'':val+unit)+' '+(R.band&&R.band.label||'')+(n?' 残り'+n+'項目':''):''},700);
}
function rich(s){return esc(s).replace(/\*\*(.+?)\*\*/g,'<strong>$1</strong>').replace(/\n/g,'<br>')}

/* カルテ用の文 */
function stamp(){var d=new Date(),p=function(n){return (n<10?'0':'')+n};return d.getFullYear()+'-'+p(d.getMonth()+1)+'-'+p(d.getDate())+' '+p(d.getHours())+':'+p(d.getMinutes())}
function inputs(k,br){var it=IT[k];return (it.f||[]).filter(function(f){return raw(f.id)!==''&&fOk(f)}).map(function(f){var u=FX[f.id].un,w=u?u.options[u.selectedIndex].text:f.unit||'',m=br&&f.abbr!=null?f.abbr:f.short||f.label;return (m?m+' ':'')+(f.type==='date'?FX[f.id].el.value:raw(f.id))+(/^[歳点分日回年%]/.test(w)?w:w?' '+w:'')}).join('、')}
function text(R){
  var F=window.ICSCopy.full,B=window.ICSCopy.brief,L=[],N=D.copyName||D.name,t=$('#ts').checked?stamp():'',miss=R.miss.length,det=[],br=[],un='';
  function MIS(){return '値と選んだ答えが違う項目：'+misText(R.mis)}
  function SB(){return R.sayB?(/^[、（]/.test(R.sayB)?'':' ')+R.sayB:''}
  if(R.copy){L=[].concat(R.copy.full?[F(R.copy.full.filter(Boolean).join('\n'))]:[],R.copy.brief?[B(R.copy.brief)]:[]);if(t)L.unshift('評価日時：'+t);if(miss&&R.copy.miss!==false)L.push('（未評価：'+R.miss.join('、')+'）');if(R.mis.length)L.push(MIS());if(cmpText)L.push(cmpText);if(D.cite)L.push(F('基準：'+D.cite));return L.join('\n')}
  IT.forEach(function(it,k){if(!vis[k]||!answered(k))return;
    var i=inputs(k),o=sel[k]>=0?it.opts[sel[k]]:null,ex=[i,o&&it.say?it.say(C):''].filter(Boolean).join('、');
    if(o&&it.yn){det.push(nm(it)+'：'+(o[0]?'あり（'+(o[0]>0?'+':'')+o[0]+'点）':'なし'));if(o[0])br.push(shortNm(it))}
    else if(o&&it.seg){det.push(nm(it)+'：'+o[1]);if(it.brief!==false)br.push((it.brief===0?'':shortNm(it)+' ')+o[1])}
    else if(o){det.push(nm(it)+'：'+o[0]+(D.type==='pick'?'':'（'+ansOf(k)+(ex?'；'+ex:'')+'）'));br.push(shortNm(it)+' '+o[0])}
    else if(i){det.push(i);br.push(inputs(k,true))}});
  if(D.type==='sum'){
    var v=R.value!=null?R.value:R.total,lab=R.band&&R.band.label&&R.band.say!==false?R.band.label:'',u=D.unit||'点',lo=D.min||0,sp=lo<0?lo+u+'から'+D.max+u:lo+'-'+D.max+u;
    un=miss?'（未評価：'+R.miss.join('、')+'）':'';
    L.push(F(N+'：'+(miss?'途中 ':'')+v+u+'（'+sp+'）'+(lab?' '+lab:'')));
    if(un)L.push(F(un));
    if(t)L.push(F('評価日時：'+t));
    if(R.un.length)L.push(F('評価不能：'+R.un.map(nm).join('、')));
    if(R.say)L.push(F(R.say));
    L.push(F(det.join('\n')));
    L.push(B((t?t+' ':'')+N+' '+(miss?'途中 ':'')+v+(D.type2==='yn'?(D.unit||'点'):'/'+D.max)+(lab?' '+lab:'')+(br.length?'（'+br.join(', ')+'）':'')+(miss?'；未評価 '+R.missS.join(', '):'')+SB()));
  }else if(D.type==='pick'){
    L.push(F(R.value+'：'+R.mean));if(R.say)L.push(F(R.say));L.push(B(R.value+(D.briefText===0?'':'（'+IT[0].opts[sel[0]][1]+'）')+SB()));if(t)L.push('評価日時：'+t);
  }else{
    if(t)L.push('評価日時：'+t);
    L.push(F(N));L.push(F(det.join('\n')));
    var rs=R.rows.map(function(r){return r[0]+' '+r[1]}),rb=R.rows.filter(function(r){return !r[2]||r[2].b!==false}).map(function(r){return (r[2]&&r[2].s||r[0])+' '+r[1]});
    L.push(F('→ '+[R.valueLabel?R.valueLabel+' '+R.value+(R.unit?' '+R.unit:''):R.value+(R.unit?' '+R.unit:'')].concat(rs).join('\n→ ')));
    if(R.band&&R.band.label)L.push(F('判定：'+R.band.label));
    if(R.say)L.push(F(R.say));
    L.push(B(N+'：'+[(R.valueLabel?R.valueLabel+' ':'')+R.value+(R.unit?' '+R.unit:'')+(R.band&&R.band.label?'（'+(R.band.s||R.band.label)+'）':'')].concat(rb).join('、')+(br.length?'（'+br.join('、')+'）':'')+SB()));
  }
  if(R.mis.length)L.push(MIS());
  if(cmpText)L.push(cmpText);
  if(D.cite)L.push(F('基準：'+D.cite));
  return L.join('\n');
}
function copy(){
  var t=plain($('#txt').textContent),say=$('#say'),ok=function(){say.textContent='コピーしました';toast('カルテ用の文をコピーしました')},ng=function(){
    var a=doc.createElement('textarea'),r=false;a.value=t;a.setAttribute('readonly','');a.style.cssText='position:fixed;top:0;left:-9999px;font-size:16px';doc.body.appendChild(a);a.select();a.setSelectionRange(0,t.length);
    try{r=doc.execCommand('copy')}catch(e){}doc.body.removeChild(a);if(r)ok();else{say.textContent='コピーできませんでした。選んである文を、手でコピーしてください。';toast('コピーできませんでした。選んである文を、手でコピーしてください');$('#txt').scrollIntoView({block:'center'});try{window.getSelection().selectAllChildren($('#txt'))}catch(e){}}};
  if(navigator.clipboard&&window.isSecureContext)navigator.clipboard.writeText(t).then(ok,ng);else ng();
}

/* 前回との比較 */
var cmpText='';
function rx(s){return s.replace(/[.*+?^${}()|[\]\\\/]/g,'\\$&')}
function compare(R){
  var box=$('#prev'),out=$('#dif'),t,ch=[],hit=0,pt=null,m,html,old=cmpText;if(!box)return;cmpText='';
  t=box.value.replace(/[０-９]/g,function(c){return String.fromCharCode(c.charCodeAt(0)-0xFEE0)});
  if(!t.trim()){out.innerHTML='';if(old)again(R);return}
  m=new RegExp(rx(D.copyName||D.name)+'[：:\\s]*(?:途中\\s*)?(-?\\d+(?:\\.\\d+)?)\\s*(?:点|\\/|（|\\()').exec(t);if(m)pt=Number(m[1]);
  var sum=0,all=true,P=D.prev?D.prev(t)||{}:{},cur=R.cur===undefined?R.total:R.cur;if(P.pt!=null)pt=P.pt;
  IT.forEach(function(it,k){if(!scored(it))return;var a=new RegExp('(?:^|\\n)[\\s・]*'+rx(nm(it))+'[：:]\\s*(UN|-?\\d+(?:\\.\\d+)?)').exec(t),b=a||new RegExp('[（(,、\\s]'+rx(shortNm(it))+'\\s+(UN|-?\\d+(?:\\.\\d+)?)(?=[,、）)；\\s]|$)').exec(t);
    if(P.it&&P.it[it.id]!=null)b=[0,String(P.it[it.id])];if(!b){all=false;return}hit++;var p=isNaN(Number(b[1]))?b[1]:Number(b[1]);if(typeof p==='number')sum+=p;if(sel[k]>=0){var n=it.opts[sel[k]][0];if(n!==p)ch.push([nm(it),shortNm(it),p,n])}});
  if(pt===null&&hit&&all)pt=round(sum);
  if(pt===null&&!hit){out.innerHTML='<p>前回の点数を読み取れませんでした。このページでコピーした文を、そのまま貼り付けてください。</p>';if(old)again(R);return}
  if(R.any){
    if(cur===null)pt=null;
    var d=pt!==null?round(cur-pt):null,sg=d>0?'+'+d:String(d);
    html=pt!==null?'<p>前回 '+pt+'点 → 今回 '+cur+'点　<strong>'+(d===0?'変化なし':sg+'点')+'</strong>'+(R.done?'':'（今回は途中）')+'</p>':'';
    if(D.change&&R.done&&d!==null){m=D.change(d,pt,cur);if(m)html+='<p>'+rich(m)+'</p>'}
    html+=ch.length?'<ul>'+ch.map(function(c){return '<li>'+esc(c[0])+'：'+c[2]+' → <b>'+c[3]+'</b></li>'}).join('')+'</ul>':hit?'<p>項目ごとの点数に変化はありません。</p>':'<p>項目ごとの点数は、前回の文から読み取れませんでした。</p>';
    out.innerHTML=html;
    if(R.done&&pt!==null)cmpText='前回比：'+pt+'点 → '+cur+'点（'+(d===0?'変化なし':sg)+(ch.length?'；'+ch.map(function(c){return c[1]+' '+c[2]+'→'+c[3]}).join(', '):'')+'）';
  }else out.innerHTML='<p>前回は '+(pt!==null?pt+'点':'項目別の点数')+' と読み取りました。今回の点数を選ぶと差が出ます。</p>';
  if(old!==cmpText)again(R);
}
function again(R){if(R.ready&&window.ICSCopy)window.ICSCopy.set($('#txt'),plain(text(R)))}

/* 関連する尺度へ値を渡す（URLの # 以降だけを使う。サーバーには送られない） */
function pairs(R){
  var q={},p;IT.forEach(function(it,k){if(!vis[k])return;if(it.key&&sel[k]>=0)q[it.key]=it.yn?(it.opts[sel[k]][0]?1:0):it.opts[sel[k]][0];
    (it.f||[]).forEach(function(f){var x;if(f.key&&f.type!=='date'&&(x=num(f.id))!==null)q[f.key]=round(x,3)})});
  if(D.out){p=D.out(C,R)||{};for(var a in p)if(p[a]!=null)q[a]=p[a];else delete q[a]}
  return q;
}
function next(R){
  var q=pairs(R);$$('#go a[data-keys]').forEach(function(a){var ks=a.getAttribute('data-keys').split(','),h=[],lab=[];ks.forEach(function(k){if(k&&q[k]!=null){h.push(k+'='+encodeURIComponent(q[k]));lab.push(k)}});
    a.href=a.getAttribute('data-to')+(h.length?'#'+h.join('&'):'');var s=$('.kw',a);if(s)s.textContent=h.length?'入力済みの'+h.length+'項目を引き継ぎます':''});
}
function take(){
  var h=location.hash.replace(/^#/,''),got=[];if(h.indexOf('=')<0)return;
  h.split('&').forEach(function(kv){var i=kv.indexOf('='),k=decodeURIComponent(kv.slice(0,i)),v;try{v=decodeURIComponent(kv.slice(i+1))}catch(e){return}
    IT.forEach(function(it,n){
      if(it.key===k&&it.opts){for(var j=0;j<it.opts.length;j++)if(it.yn?(it.opts[j][0]?'1':'0')===v:String(it.opts[j][0])===v){sel[n]=j;hand[n]=true;paint(n);got.push(it.short||it.label)}}
      (it.f||[]).forEach(function(f){if(f.key===k&&/^-?\d+(\.\d+)?$/.test(v)){FX[f.id].el.value=v;if(num(f.id)===null){FX[f.id].el.value='';return}got.push((f.short||f.label)+' '+v+(f.unit||(f.units?f.units[0][0]:'')));if(it.auto)autoPick(n)}});
    })});
  try{history.replaceState(null,'',location.pathname+location.search)}catch(e){}
  if(got.length){IT.forEach(function(it,n){if(it.auto)autoPick(n)});root.setAttribute('data-dirty','1');$('#carryT').textContent='前の画面から引き継ぎました：'+got.join('、')+'。違うところは選び直してください。';$('#carry').hidden=false}
}

/* 操作 */
function setOpen(k,b){var e=EL[k],h;if(!e||!e.classList.contains("it"))return;e.classList.toggle("open",b);h=$(".it-t",e);if(h)h.setAttribute("aria-expanded",String(b));if(b)opened=k;else if(opened===k)opened=-1}
function only(k){IT.forEach(function(x,i){if(i!==k&&EL[i]&&EL[i].classList.contains('open'))setOpen(i,false)});if(k>=0)setOpen(k,true)}
function nextMiss(k){var i,n=IT.length,j;for(i=1;i<=n;i++){j=(k+i)%n;if(vis[j]&&!optional(IT[j])&&!answered(j))return j}return -1}
function place(e,top){var t=e.getBoundingClientRect().top;window.scrollBy(0,t-Math.max(8,Math.min(top,Math.round(window.innerHeight*.28))))}
function advance(k){
  var top=EL[k].getBoundingClientRect().top,n,t;update();n=nextMiss(k);
  if(D.solo){return}
  setOpen(k,false);
  if(n>=0){setOpen(n,true);t=EL[n]}else t=window.innerWidth<960?$('#result'):EL[k];
  place(t,top);guard=Date.now()+260;
  var fo=n>=0?($('.it-t',EL[n])||$('input,button',EL[n])):t;if(fo&&fo.focus&&!(fo.tagName==='INPUT'))try{fo.focus({preventScroll:true})}catch(e){}
}
/* 答えたことで現れた項目が画面の外なら、見える所まで送る */
function show(k){var e=EL[k],r=e.getBoundingClientRect();if(r.top>=0&&r.bottom<=window.innerHeight-84)return;e.scrollIntoView({block:'nearest'});if(e.getBoundingClientRect().top!==r.top)guard=Date.now()+260}
/* 未入力の項目へ移る。数値の項目は、空いている欄に合わせる */
function togo(R){return !!(R&&R.any&&R.miss.length&&!(R.band&&R.band.label))}
function goTo(k){var it=IT[k],x=null;if(!quick&&!D.solo)only(k);if($('#its').hidden)$('#fm button').click();
  if(!it.opts)it.f.some(function(f){if(f.opt||fOk(f))return false;x=FX[f.id];return true});
  (x?x.box:EL[k]).scrollIntoView({block:'center'});x=x?x.el:$('input,.it-t,button',EL[k]);if(x)try{x.focus({preventScroll:true})}catch(z){}}
function dirty(){root.setAttribute('data-dirty','1')}
function choose(k,o){var i,was=vis.slice();dirty();sel[k]=o;hand[k]=true;paint(k);autoNote(k);IT.forEach(function(it,i){if(!it.link||i===k)return;if(it.auto&&!hand[i])autoPick(i);else{paint(i);autoNote(i)}});if(!quick&&EL[k].classList.contains('it'))advance(k);else{update();if(!quick&&!D.solo&&opened<0){i=nextMiss(k);if(i>=0)setOpen(i,true)}for(i=0;i<IT.length;i++)if(vis[i]&&!was[i]&&!answered(i)){show(i);break}}}
function fillOpt(k){var it=IT[k],f=D.fill,i;if(!f||!it.opts||(f.only?f.only.indexOf(it.id)<0:it.seg))return -1;for(i=0;i<it.opts.length;i++)if(it.opts[i][0]===(f.score==null?0:f.score))return i;return -1}
function keep(){return {s:sel.slice(),h:hand.slice(),f:Object.keys(FX).map(function(i){return [i,FX[i].el.value,FX[i].un?FX[i].un.selectedIndex:0]}),p:path.slice()}}
function restore(z){sel=z.s.slice();hand=z.h.slice();z.f.forEach(function(a){FX[a[0]].el.value=a[1];if(FX[a[0]].un)FX[a[0]].un.selectedIndex=a[2];fieldCheck(a[0])});path=z.p.slice();IT.forEach(function(x,k){paint(k);autoNote(k)});flow();update()}
function toast(m,fn){var t=$('#toast');clearTimeout(toastT);$('span',t).textContent=m;var b=$('button',t);b.hidden=!fn;b.onclick=function(){t.hidden=true;if(fn)fn()};t.hidden=false;toastT=setTimeout(function(){t.hidden=true},fn?9000:2600)}
function reset(){var z=keep();IT.forEach(function(x,k){sel[k]=-1;hand[k]=false});Object.keys(FX).forEach(function(i){FX[i].el.value='';fieldCheck(i)});path=[];IT.forEach(function(it,k){paint(k);var a=$('.auto',EL[k]);if(a)a.hidden=true});
  if($('#prev'))$('#prev').value='';$('#carry').hidden=true;$('#say').textContent='';root.removeAttribute('data-dirty');flow();update();if(!quick&&!D.solo)only(nextMiss(-1));window.scrollTo(0,0);toast('入力を消しました',function(){restore(z);dirty()})}
function firstAcc(){for(var i=0;i<IT.length;i++)if(vis[i]&&EL[i].classList.contains('it'))return i;return -1}
function mode(q,save){quick=q;$('#form').classList.toggle('quick',q);$$('#md button').forEach(function(b){b.setAttribute('aria-pressed',String((b.getAttribute('data-m')==='quick')===q))});
  if(q)only(-1),IT.forEach(function(x,i){setOpen(i,false)});else if(!D.solo){var n=nextMiss(-1);only(n>=0?n:-1)}
  if(save&&!D.entry)try{localStorage.setItem('ics-scale-mode',q?'quick':'detail')}catch(e){}}

/* 質問で選ぶ */
function flow(){
  var b=$('#flow'),F=D.flow,i=0,h='',a,n;if(!b)return;
  path.forEach(function(x){h+='<li>'+esc(F[i].q)+' → <b>'+esc(F[i].a[x][0])+'</b></li>';a=F[i].a[x][1];i=typeof a==='number'?a:-1;n=a});
  h=h?'<ol>'+h+'</ol>':'';
  if(i<0)h+='<p class="fr">'+esc((D.pre||'')+IT[0].opts[n.p][0]+'：'+IT[0].opts[n.p][1])+'</p>';
  else h+='<p class="fq" tabindex="-1">'+esc(F[i].q)+'</p>'+(F[i].h?'<p class="fh">'+esc(F[i].h)+'</p>':'')+'<div class="fb">'+F[i].a.map(function(x,j){return '<button type="button" data-a="'+j+'">'+esc(x[0])+'</button>'}).join('')+'</div>';
  if(path.length)h+='<button type="button" class="lnk" data-back="1">1つ前の質問に戻る</button>';
  b.innerHTML=h;
}
doc.addEventListener('click',function(e){
  var t=e.target.closest?e.target:e.target.parentNode,b,k,x;if(!t||!t.closest)return;
  if((b=t.closest('[data-o]'))){if(Date.now()<guard)return;k=+t.closest('[data-k]').getAttribute('data-k');choose(k,+b.getAttribute('data-o'));return}
  if((b=t.closest('.it-t'))){k=+t.closest('[data-k]').getAttribute('data-k');if(quick)EL[k].classList.toggle('full');else if(!D.solo){if(EL[k].classList.contains('open'))setOpen(k,false);else{var y=EL[k].getBoundingClientRect().top;only(k);place(EL[k],y)}}return}
  if((b=t.closest('.clr'))){k=+t.closest('[data-k]').getAttribute('data-k');sel[k]=-1;hand[k]=false;paint(k);autoNote(k);update();return}
  if((b=t.closest('.nx'))){advance(+t.closest('[data-k]').getAttribute('data-k'));return}
  if((b=t.closest('#md button'))){mode(b.getAttribute('data-m')==='quick',true);return}
  if((b=t.closest('#fm button'))){x=b.getAttribute('data-m')==='flow';$$('#fm button').forEach(function(z){z.setAttribute('aria-pressed',String(z===b))});$('#flow').hidden=!x;$('#its').hidden=x;return}
  if((b=t.closest('#flow [data-a]'))){var i=0;path.forEach(function(z){i=D.flow[i].a[z][1]});path.push(+b.getAttribute('data-a'));x=D.flow[i].a[path[path.length-1]][1];if(typeof x!=='number'){dirty();sel[0]=x.p;hand[0]=true;paint(0)}flow();update();x=$('#flow .fq');if(x)try{x.focus({preventScroll:true})}catch(z){}return}
  if(t.closest('#flow [data-back]')){path.pop();sel[0]=-1;paint(0);flow();update();return}
  if((b=t.closest('[data-goto]'))){goTo(+b.getAttribute('data-goto'));return}
  if(t.closest('#fill')){var z=keep();dirty();IT.forEach(function(it,i){if(vis[i]&&!answered(i)){var o=fillOpt(i);if(o>=0){sel[i]=o;paint(i)}}});IT.forEach(function(it,i){if(it.auto&&it.link&&!hand[i])autoPick(i)});if(!quick&&!D.solo)only(nextMiss(-1));update();toast(D.fill.done||'残りの項目を入力しました',function(){restore(z)});return}
  if(t.closest('#copy')){copy();return}
  if(t.closest('#db')){if(last&&last.ready&&last.done)copy();else if(togo(last))goTo(last.missK[0]);else $('#result').scrollIntoView({block:'start'});return}
  if(t.closest('#dvb')){$('#result').scrollIntoView({block:'start'});return}
  if(t.closest('#reset')||t.closest('#carryX')){reset();return}
  if(t.closest('#prt')){window.print();return}
  if(t.closest('#prs')){$('#sheet details').open=true;doc.body.classList.add('sheetonly');window.print();setTimeout(function(){doc.body.classList.remove('sheetonly')},500);return}
  if((b=t.closest('#swb'))){x=$('#sw');x.hidden=!x.hidden;b.setAttribute('aria-expanded',String(!x.hidden));if(!x.hidden){if(!x.getAttribute('data-r'))list('');x.setAttribute('data-r','1');$('#swq').focus()}return}
});
function onField(e){var id=e.target.id,m=/^[fu]-(.+)$/.exec(id),k,it;if(e.target.id==='ts'){update();return}if(!m||!FX[m[1]])return;k=FX[m[1]].k;it=IT[k];dirty();fieldCheck(m[1],e.type==='input');
  IT.forEach(function(x,i){if(!x.auto)return;if(i===k||x.link&&!hand[i])autoPick(i);else if(x.link){paint(i);autoNote(i)}});paint(k);update()}
doc.addEventListener('input',function(e){if(e.target.id==='prev'){update();return}if(e.target.id==='swq'){list(e.target.value);return}onField(e)});
doc.addEventListener('change',function(e){if(e.target.id==='prev'||e.target.id==='swq')return;onField(e)});
doc.addEventListener('keydown',function(e){
  var t=e.target,k,i,o,s=$('#sw');
  if(e.key==='Enter'&&t.tagName==='INPUT'&&/^f-/.test(t.id)){e.preventDefault();o=$$('#its input').filter(function(x){return x.offsetParent});i=o.indexOf(t);if(o[i+1])o[i+1].focus();else t.blur();return}
  if(e.key==='Escape'&&!s.hidden){s.hidden=true;$('#swb').setAttribute('aria-expanded','false');$('#swb').focus();return}
  if(e.ctrlKey||e.metaKey||e.altKey||/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName)||!/^[0-9]$/.test(e.key)||!$('#md'))return;
  k=t.closest&&t.closest('[data-k]')?+t.closest('[data-k]').getAttribute('data-k'):quick?nextMiss(-1):opened;
  if(k<0||k==null||!IT[k].opts)return;
  for(i=0;i<IT[k].opts.length;i++)if(String(IT[k].opts[i][0])===e.key){e.preventDefault();choose(k,i);if(quick){o=nextMiss(k);if(o>=0){o=$('[data-o]',EL[o]);if(o)o.focus()}}return}
});

/* 尺度の切り替え */
function key(s){return String(s).toLowerCase().replace(/[Ａ-Ｚａ-ｚ０-９]/g,function(c){return String.fromCharCode(c.charCodeAt(0)-0xFEE0)}).toLowerCase().replace(/₂/g,'2').replace(/₀/g,'0').replace(/[ァ-ヶ]/g,function(c){return String.fromCharCode(c.charCodeAt(0)-0x60)}).replace(/[\s・\-－&＆／\/]/g,'')}
function list(q){
  var L=window.SCALE_LIST,w=String(q||'').split(/[\s　]+/).filter(Boolean).map(key),h='',n=0;
  L.g.forEach(function(g,gi){var a=L.s.filter(function(x){return x[3]===gi&&w.every(function(y){return key(x[1]+x[2]+x[4]).indexOf(y)>=0})});if(!a.length)return;n+=a.length;
    h+='<h2>'+esc(g)+'</h2><ul>'+a.map(function(x){return '<li><a href="'+x[0]+'.html"'+(x[0]===D.slug?' aria-current="page"':'')+'>'+esc(x[1])+'<small>'+esc(x[2])+'</small></a></li>'}).join('')+'</ul>'});
  $('#swl').innerHTML=h||'<p class="fine">見つかりませんでした。別の言葉か、<a href="index.html">ツール一覧</a>から探してください。</p>';
}

/* 起動 */
var q0=false;try{q0=localStorage.getItem('ics-scale-mode')==='quick'}catch(e){}
take();
if($('#md'))mode(D.entry?true:q0,false);else if(D.solo)IT.forEach(function(x,k){setOpen(k,true)});else if(firstAcc()>=0)only(nextMiss(-1));
flow();IT.forEach(function(x,k){paint(k)});
if(window.ICSCopy)window.ICSCopy.onChange(function(){$('#say').textContent=''});
update();
/* 検査用。set({項目id:点または選択肢の番号の文字列'#1', 欄id:値, 欄id_u:単位の番号}) */
function setAll(o){var q=quick;reset();Object.keys(FX).forEach(function(i){if(FX[i].un)FX[i].un.selectedIndex=0});quick=true;Object.keys(o).forEach(function(id){var v=o[id],k,j,f=FX[id.replace(/_u$/,'')];if(FX[id]){FX[id].el.value=v;fieldCheck(id);IT.forEach(function(x,i){if(x.auto&&(i===FX[id].k||x.link)&&!hand[i])autoPick(i)});update();return}
  if(/_u$/.test(id)&&f){f.un.selectedIndex=v;if(IT[f.k].auto)autoPick(f.k);update();return}
  k=IX[id];if(k==null)throw new Error('項目がありません：'+id);update();if(typeof v==='string'&&v.charAt(0)==='#')j=+v.slice(1);else for(j=0;j<IT[k].opts.length;j++)if(IT[k].opts[j][0]===v)break;if(!IT[k].opts[j])throw new Error('選択肢がありません：'+id+'='+v);if(!vis[k])throw new Error('表示されていない項目です：'+id);choose(k,j)});quick=q;update();$('#toast').hidden=true;return last}
window.ICSScale={set:setAll,result:function(){return last},text:function(){return $('#txt').textContent},pick:function(id,i){choose(IX[id],i)},state:function(){return {sel:sel.slice(),quick:quick}}};
})();

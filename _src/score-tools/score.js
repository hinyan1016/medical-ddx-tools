(function(){
'use strict';
var cfg=JSON.parse(document.getElementById('config').textContent);
var id=function(key){return document.getElementById(key)};
var current=0,version=0,rows=[],answers=[],isLong=false,showAll=false;
function make(tag,text,cls){
  var e=document.createElement(tag);
  if(text!=null)e.textContent=text;
  if(cls)e.className=cls;
  return e;
}
function setShown(index,focus){
  current=index;
  id('parts').classList.toggle('one',isLong&&!showAll);
  id('jump').value=String(index);
  rows.forEach(function(row,i){id('part'+i).hidden=isLong&&!showAll&&i!==index});
  id('prev').disabled=index===0;
  id('next').textContent=index===rows.length-1?'結果を見る':'次の項目へ';
  id('prev').hidden=id('next').hidden=!isLong||showAll;
  if(focus){
    var dest=id('part'+index);
    dest.focus({preventScroll:true});
    dest.scrollIntoView({block:'start'});
  }
}
function fill(){
  rows=cfg.sets[version];
  answers=rows.map(function(){return ''});
  current=0;
  isLong=rows.length>3;
  id('jump').hidden=id('all').hidden=!isLong;
  id('all').textContent=showAll?'項目ごとに表示':'全項目を一覧表示';
  id('jump').textContent=id('parts').textContent='';
  rows.forEach(function(row,i){
    var block=make('div',null,'part'),field=make('fieldset');
    block.id='part'+i;
    block.tabIndex=-1;
    field.appendChild(make('legend',row.title));
    if(row.note)field.appendChild(make('p',row.note,'note'));
    var opts=make('div',null,'choices');
    row.keys.forEach(function(k){
      var label=make('label',null,'pick'),radio=make('input');
      radio.type='radio';radio.name='part-'+i;radio.value=k;
      label.appendChild(make('b',k));
      label.appendChild(make('span',row.scores[k]));
      label.appendChild(radio);
      opts.appendChild(label);
      radio.addEventListener('change',function(){
        answers[i]=k;
        current=i;
        update();
      });
    });
    field.appendChild(opts);block.appendChild(field);
    if(rows.length>1){
      var undo=make('button','この項目を未選択に戻す','clear-one');
      undo.type='button';undo.hidden=true;undo.style.marginTop='10px';
      undo.addEventListener('click',function(){
        answers[i]='';update();field.querySelector('input').focus();
      });
      block.appendChild(undo);
    }
    id('parts').appendChild(block);
    id('jump').appendChild(new Option(row.title,String(i)));
  });
  if(id('eligible'))id('eligible').checked=false;
  setShown(0,false);
  update();
}
function update(){
  var count=0,total=0,blocked=false,lines=[],missing=[],single=rows.length===1;
  var ok=!id('eligible')||id('eligible').checked;
  rows.forEach(function(row,i){
    var val=answers[i],part=id('part'+i);
    Array.prototype.forEach.call(part.querySelectorAll('input'),function(inp){
      inp.checked=inp.value===val;
      inp.parentNode.classList.toggle('chosen',inp.checked);
    });
    if(part.querySelector('.clear-one'))part.querySelector('.clear-one').hidden=!val;
    id('jump').options[i].textContent=row.title+(val?'　［'+val+'］':'');
    if(val===''){missing.push(i);return}
    count++;
    if(val==='UN'||val==='NT'||val==='保留')blocked=true;
    else total+=Number(val)*(row.weight||1);
    lines.push(row.title+' '+val);
    lines.push(ICSCopy.full('　'+row.scores[val]));
  });
  var done=count===rows.length&&!blocked&&ok;
  var name=cfg.short+(cfg.versions?'（'+cfg.versions[version]+'）':'');
  var text=done?(cfg.short==='mRS'?'mRS '+total:cfg.versions?cfg.versions[version]+' '+total+'群':total+' / '+cfg.max+' 点'):
    (blocked?'合計保留':!ok&&count===rows.length?'対象を確認':(count?'入力中':'未選択'));
  var why=blocked?'評価できない項目を0点に置き換えず、合計を保留します。':
    !ok?'対象と評価時点の確認が必要です。':
    !count?(single?'選んだ段階と所見を表示します。':'すべての項目を選ぶと合計点と内訳を表示します。'):
    missing.length?'未選択　'+rows[missing[0]].title+(missing.length>1?' ほか'+(missing.length-1)+'項目':''):
    single?rows[0].scores[answers[0]]:cfg.complete;
  id('short').textContent=done||blocked||!ok&&count===rows.length?text:single?'所見を選択':'入力状況';
  id('value').textContent=done||blocked||!ok&&count===rows.length?text:single?'選択待ち':'— / '+cfg.max+' 点';
  id('count').textContent=single?'':count+' / '+rows.length+' 項目';
  id('explain').textContent=why;
  id('progress').max=rows.length;id('progress').value=count;
  id('unfilled').hidden=!missing.length||single||!count;
  id('progress').hidden=single;
  id('unfilled').onclick=function(){setShown(missing[0],true)};
  id('reset').disabled=!count&&(!id('eligible')||!ok);
  id('summary').hidden=id('output').hidden=!done;
  id('copy').disabled=!done;
  id('status').textContent='';
  if(done){
    var body=[(single?text:name+' '+text)+'（学習用）'];
    if(cfg.versions)body[0]='Fisher分類 '+body[0];
    if(single)body.push(why);else body=body.concat(lines);
    if(cfg.warn)body.push(cfg.warn);
    ICSCopy.set(id('summary'),body.join('\n').replace(/[～〜]/g,'-'));
  }else ICSCopy.set(id('summary'),'');
  id('resultLink').textContent=count&&missing.length&&!single?'未選択へ ↓':'結果へ ↓';
  id('jump').value=String(current);
}
id('resultLink').onclick=function(e){
  var m=answers.indexOf('');
  if(m>=0&&rows.length>1&&answers.some(Boolean)){e.preventDefault();setShown(m,true)}
};
id('jump').onchange=function(){setShown(Number(this.value),true)};
id('all').onclick=function(){showAll=!showAll;this.textContent=showAll?'項目ごとに表示':'全項目を一覧表示';setShown(current,true)};
id('prev').onclick=function(){if(current>0)setShown(current-1,true)};
id('next').onclick=function(){if(current<rows.length-1)setShown(current+1,true);else id('result').focus()};
id('reset').onclick=function(){if(answers.filter(Boolean).length>1&&!confirm('選択した内容をすべてリセットしますか？'))return;fill();id('form').focus()};
if(id('eligible'))id('eligible').onchange=update;
if(cfg.versions)cfg.versions.forEach(function(v,i){
  var btn=make('button',v);
  btn.type='button';btn.setAttribute('aria-pressed',String(i===0));
  btn.onclick=function(){
    if(version===i)return;
    version=i;
    Array.prototype.forEach.call(id('versions').children,function(e){e.setAttribute('aria-pressed',String(e===btn))});
    fill();
  };
  id('versions').appendChild(btn);
});
id('copy').onclick=function(){
  if(this.disabled)return;
  var text=id('summary').textContent.replace(/[～〜]/g,'-');
  function finish(ok){if(text===id('summary').textContent.replace(/[～〜]/g,'-'))id('status').textContent=ok?'コピーしました。':'表示された結果を選択してコピーしてください。'}
  function fallback(){
    var temp=make('textarea');temp.value=text;temp.style.cssText='position:fixed;left:0;top:0;opacity:0';
    document.body.appendChild(temp);temp.select();
    try{finish(document.execCommand('copy'))}catch(e){finish(false)}
    document.body.removeChild(temp);id('copy').focus();
  }
  if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(text).then(function(){finish(true)},fallback);
  else fallback();
};
fill();
})();

"""Builds the Telegram Mini App page (index.html) from the PIN app page (daily-check/src/App.html).

The PIN app stays the one place where screens are designed. This script copies it and changes
only what is different inside Telegram:
  - login with the Telegram identity (PIN typed once to link the account; "Switch user" relinks),
  - server calls with fetch() to the Mini App deployment instead of google.script.run,
  - photos with a camera inside the page (Telegram on Android opens the gallery for <input capture>),
  - drawing on photos (red pen, undo, done), voice notes on issues, voice playback on issue cards.
Each change finds an exact piece of App.html; if App.html changed there, the build stops and says where.

Run:  python3 tools/build.py            (writes index.html next to this folder)
"""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.environ.get('APP_HTML') or os.path.join(ROOT, '..', 'daily-check', 'src', 'App.html')
API = 'https://script.google.com/macros/s/AKfycbz5gKT5TawvZuzUuPHHCiUuM4twsyXlrpP2bk3qyUvdEh6s5Imv7rZlSYfHJvBBOto/exec'

s = open(SRC, encoding='utf-8').read()

def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
        sys.exit('build.py: expected %d match(es), found %d, for:\n  %s' % (count, n, old[:120]))
    s = s.replace(old, new)

def rex(pattern, new):
    global s
    s2, n = re.subn(pattern, lambda m: new, s, flags=re.S)
    if n != 1:
        sys.exit('build.py: expected 1 match, found %d, for pattern:\n  %s' % (n, pattern[:120]))
    s = s2

# ---------- head ----------
rep('<base target="_top">\n', '<meta name="robots" content="noindex">\n<title>AVH Daily Room Check</title>\n'
    '<script src="https://telegram.org/js/telegram-web-app.js"></script>\n')
rep('.file input{display:none}', '''.file input{display:none}
button.file{width:100%;background:none}
.cam{position:fixed;inset:0;background:#000;z-index:40;display:flex;flex-direction:column}
.cam video,.cam canvas{flex:1;width:100%;min-height:0;object-fit:contain;background:#000;touch-action:none}
.cam .cb{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:16px 20px calc(16px + env(safe-area-inset-bottom,0px))}
.cam .shot{width:76px;height:76px;border-radius:50%;border:5px solid #fff;background:#e33;padding:0}
.cam .cx{background:none;color:#fff;border:1px solid #fff8;min-width:90px}
.cam .ok{background:#2e7d4f;color:#fff;border:0;min-width:90px}
.cam .tip{color:#fff;text-align:center;font-size:14px;padding:10px 12px 0;padding-top:calc(10px + env(safe-area-inset-top,0px))}
.photos figure .pen{left:-8px;right:auto}
.voice{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.voice audio{flex:1;min-width:180px;height:40px}
.voice .rec{border-color:var(--bad);color:var(--bad);font-weight:600}
.voice .rec.on{background:var(--bad);color:#fff}''')

# ---------- shared: server, Telegram, fetch ----------
rep("var PIN_KEY='avh-daily-pin', PIN='', ME=null, VIEW='';",
"""/* Server: the AVH Daily Check Apps Script, Telegram door (doPost in Telegram.js). */
var API='%s';
var TG=window.Telegram&&Telegram.WebApp, INIT=(TG&&TG.initData)||'';
if(TG){ try{TG.ready();TG.expand();if(TG.disableVerticalSwipes)TG.disableVerticalSwipes();}catch(e){} }
var PIN='tg', ME=null, VIEW='', SW=false;""" % API)
rex(r"try\{ google\.script\.url\.getLocation\(.*?\}catch\(e\)\{\}",
"""/* Link from a Telegram alert: t.me/<bot>?startapp=room05 (or ?room=05) opens that room's issues. */
(function(){ var r=(TG&&TG.initDataUnsafe&&TG.initDataUnsafe.start_param)||new URLSearchParams(location.search).get('room')||'';
  LINK_ROOM=String(r).replace(/\\D/g,'').slice(0,3); if(LINK_ROOM.length===1) LINK_ROOM='0'+LINK_ROOM; })();""")
rep("function call(fn){var a=[].slice.call(arguments,1);return new Promise(function(res,rej){var r=google.script.run.withSuccessHandler(res).withFailureHandler(rej);r[fn].apply(r,a);});}",
"""function call(fn){var a=[].slice.call(arguments,1);
  return fetch(API,{method:'POST',body:JSON.stringify({fn:fn,args:a,initData:INIT})})
    .then(function(r){return r.json();},function(){throw new Error('no connection');})
    .then(function(r){ if(!r||!r.ok) throw new Error((r&&r.error)||'server error'); return r.data; });}""")

# "Switch user" = type another PIN; this Telegram account then opens as that person.
rep("  $('logout').onclick=function(){ store(PIN_KEY,null); PIN=''; ME=null; askPin(); };",
    "  $('logout').onclick=function(){ askPin('',true); };")

# ---------- login with Telegram ----------
rex(r"function askPin\(text\)\{.*?\n\}\nfunction login\(\)\{.*?\n\}\n",
r'''function screen(h){ foot.hidden=true; app.className=''; app.innerHTML='<div class="card" style="max-width:380px;width:100%;margin:40px auto"><h1>Daily room check</h1><p class="muted">Angkor Village Hotel</p>'+h+'</div>'; }
function askPin(text,sw){
  if(sw!==undefined) SW=sw;
  screen('<p>'+(SW?'Type the PIN of the person to switch to. This phone then opens as that person.':'First time here: type your PIN once. After that, Telegram knows it is you.')+'</p>'+
    '<div><label for="pin">Your PIN</label><input id="pin" type="password" inputmode="numeric" autocomplete="off"></div>'+
    (text?'<p class="err" role="alert">'+esc(text)+'</p>':'')+'<button class="primary" id="go">'+(SW?'Switch':'Link my Telegram')+'</button>'+(SW&&ME?'<button id="pcancel">Cancel</button>':''));
  var pc=$('pcancel'); if(pc) pc.onclick=function(){ SW=false; go(VIEW); };
  var i=$('pin'); i.focus();
  function doIt(){ if(!i.value.trim()){i.focus();return;} var b=$('go'); b.disabled=true; b.textContent='Checking…';
    call('linkTelegram',i.value.trim()).then(function(){ SW=false; login(); })
    .catch(function(e){ askPin(/Wrong PIN/.test(msg(e))?'Wrong PIN. Try again.':msg(e)); }); }
  $('go').onclick=doIt; i.onkeydown=function(e){if(e.key==='Enter')doIt();};
}
function login(){
  if(!INIT){ screen('<p class="err">Open this app from the hotel bot in Telegram.</p>'); return; }
  app.innerHTML='<p class="muted">Loading…</p>';
  call('login',PIN).then(function(me){ ME=me; PRECFG=me.cfg||null; delete me.cfg; go(me.views[0]); })
  .catch(function(e){ var m=msg(e);
    if(m==='NOT_LINKED'){ askPin(); return; }
    screen('<p class="err" role="alert">'+esc(m.replace(/^SESSION_OLD: /,''))+'</p><button class="primary" id="retry">Try again</button>'); $('retry').onclick=login; });
}

/* ---------- camera inside the page ----------
   snap(cb): shows the camera, one tap takes the photo, cb(full, thumb). Falls back to the file picker. */
function snap(cb){
  function fallback(){ var f=document.createElement('input'); f.type='file'; f.accept='image/*'; f.setAttribute('capture','environment');
    f.onchange=function(){ if(f.files[0]) shrink(f.files[0],function(d,t){ if(d) cb(d,t); }); }; f.click(); }
  if(!navigator.mediaDevices||!navigator.mediaDevices.getUserMedia){ fallback(); return; }
  navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'},width:{ideal:1920},height:{ideal:1080}},audio:false}).then(function(st){
    var z=document.createElement('div'); z.className='cam';
    z.innerHTML='<video playsinline autoplay muted></video><div class="cb"><button class="cx">Cancel</button><button class="shot" aria-label="Take photo"></button><span style="min-width:90px"></span></div>';
    document.body.appendChild(z);
    var v=z.querySelector('video'); v.srcObject=st;
    function stop(){ st.getTracks().forEach(function(t){t.stop();}); z.remove(); }
    z.querySelector('.cx').onclick=stop;
    z.querySelector('.shot').onclick=function(){ if(!v.videoWidth) return;
      var c=document.createElement('canvas'); c.width=v.videoWidth; c.height=v.videoHeight;
      c.getContext('2d').drawImage(v,0,0); stop(); cb(scaled(c,1024,0.6),scaled(c,200,0.6)); };
  }).catch(function(){ fallback(); });
}

/* ---------- drawing on a photo ----------
   draw(src, cb): full screen, red pen with the finger, Undo, Done -> cb(full, thumb). Cancel keeps the photo as it was. */
function draw(src,cb){
  var img=new Image();
  img.onload=function(){
    var z=document.createElement('div'); z.className='cam';
    z.innerHTML='<div class="tip">Draw with your finger to show the problem</div><canvas></canvas>'+
      '<div class="cb"><button class="cx" id="dcancel">Cancel</button><button class="cx" id="dundo">↶ Undo</button><button class="ok" id="dok">✓ Done</button></div>';
    document.body.appendChild(z);
    var cv=z.querySelector('canvas'), x=cv.getContext('2d'), lines=[], cur=null;
    var k=Math.min(1,1024/Math.max(img.width,img.height)); cv.width=Math.round(img.width*k); cv.height=Math.round(img.height*k);
    function paint(){ x.drawImage(img,0,0,cv.width,cv.height); x.lineCap='round'; x.lineJoin='round'; x.strokeStyle='#e01b1b'; x.lineWidth=Math.max(5,cv.width/110);
      lines.forEach(function(l){ x.beginPath(); l.forEach(function(p,i){ i?x.lineTo(p[0],p[1]):x.moveTo(p[0],p[1]); }); if(l.length===1) x.lineTo(l[0][0]+.1,l[0][1]); x.stroke(); }); }
    function pt(e){ var r=cv.getBoundingClientRect(), s=Math.min(r.width/cv.width,r.height/cv.height), ox=(r.width-cv.width*s)/2, oy=(r.height-cv.height*s)/2;
      return [(e.clientX-r.left-ox)/s,(e.clientY-r.top-oy)/s]; }
    cv.addEventListener('pointerdown',function(e){ e.preventDefault(); cv.setPointerCapture(e.pointerId); cur=[pt(e)]; lines.push(cur); paint(); });
    cv.addEventListener('pointermove',function(e){ if(!cur) return; e.preventDefault(); cur.push(pt(e)); paint(); });
    ['pointerup','pointercancel'].forEach(function(t){ cv.addEventListener(t,function(){ cur=null; }); });
    z.querySelector('#dundo').onclick=function(){ lines.pop(); paint(); };
    z.querySelector('#dcancel').onclick=function(){ z.remove(); };
    z.querySelector('#dok').onclick=function(){ z.remove(); if(lines.length) cb(cv.toDataURL('image/jpeg',0.6),scaled(cv,200,0.6)); };
    paint();
  };
  img.onerror=function(){ toast('Could not open this photo.'); };
  img.src=src;
}
/* Full photo for drawing: still on the phone (FULL), or fetched back from Drive once uploaded. */
var FULL={};
function fullOf(p){ p=pic(p); if(p.d) return Promise.resolve(p.d); if(FULL[p.n]) return Promise.resolve(FULL[p.n]);
  var m=String(p.u||'').match(/\/d\/([\w-]+)/); return m?call('getPhotoData',PIN,m[1]):Promise.resolve(p.t); }

/* ---------- voice notes ----------
   recVoice(btn, done): tap to record, tap again to stop (max 60 s). done({d: dataURL, type, secs}). */
var REC=null;
function voiceType(){ var t=['audio/mp4','audio/webm;codecs=opus','audio/webm'];
  for(var i=0;i<t.length;i++) if(window.MediaRecorder&&MediaRecorder.isTypeSupported&&MediaRecorder.isTypeSupported(t[i])) return t[i]; return ''; }
function recVoice(btn,done){
  if(REC){ REC.stop(); return; }
  if(!navigator.mediaDevices||!window.MediaRecorder){ toast('This phone cannot record here.'); return; }
  navigator.mediaDevices.getUserMedia({audio:true}).then(function(st){
    var ty=voiceType(), o={audioBitsPerSecond:48000}, ch=[], t0=Date.now(), tick; if(ty) o.mimeType=ty;
    var r; try{ r=new MediaRecorder(st,o); }catch(e){ r=new MediaRecorder(st); }
    REC=r; r.ondataavailable=function(e){ if(e.data&&e.data.size) ch.push(e.data); };
    r.onstop=function(){ clearInterval(tick); st.getTracks().forEach(function(t){t.stop();}); REC=null;
      var b=new Blob(ch,{type:r.mimeType||'audio/mp4'}), secs=Math.max(1,Math.round((Date.now()-t0)/1000));
      var f=new FileReader(); f.onload=function(){ done({d:f.result,type:b.type,secs:secs,u:''}); }; f.readAsDataURL(b); };
    r.start(); btn.classList.add('on');
    tick=setInterval(function(){ var s=Math.floor((Date.now()-t0)/1000); btn.textContent='⏹ Stop '+s+' s'; if(s>=60) r.stop(); },250);
    btn.textContent='⏹ Stop 0 s';
  }).catch(function(e){ toast('Microphone refused ('+((e&&e.name)||'error')+'). Allow it for Telegram in the phone settings.'); });
}
function b64(d){ return d.split(',')[1]; }
''')

# Upload queue: a photo redrawn while its upload runs must not be marked as sent with the old picture.
rep("""  UPBUSY=true;
  call('uploadPhoto',PIN,p.d.split(',')[1],p.n||(stampNow()+'.jpg'))
    .then(function(u){ p.u=u; p.d=null; saveDraft(); },function(){ p.fail=1; })""",
"""  UPBUSY=true; var ver=p.ver||0, sent=p.d;
  call('uploadPhoto',PIN,p.d.split(',')[1],p.n||(stampNow()+'.jpg'))
    .then(function(u){ if((p.ver||0)!==ver) return; FULL[p.n]=sent; p.u=u; p.d=null; saveDraft(); },function(){ p.fail=1; })""")

# ---------- daily check: camera, drawing, voice ----------
rep("""'<figure><img src="'+pic(p).t+'" alt="Photo"><button data-del="'+esc(q.id)+'" data-k="'+k+'" aria-label="Remove photo">✕</button></figure>'""",
    """'<figure><img src="'+pic(p).t+'" alt="Photo"><button class="pen" data-draw="'+esc(q.id)+'" data-k="'+k+'" aria-label="Draw on photo">✏️</button><button data-del="'+esc(q.id)+'" data-k="'+k+'" aria-label="Remove photo">✕</button></figure>'""")
rex(r"""      '<label class="file">'\+\(a\.photos\.length\?'Add another photo':'Take a photo'\)\+\(photoNeeded\(q\)&&!a\.photos\.length\?' <span class="req">&nbsp;required</span>':''\)\+'<input type="file" accept="image/\*" capture="environment" multiple data-p="'\+esc\(q\.id\)\+'"></label>'\+""",
"""      '<button class="file" data-p="'+esc(q.id)+'">📷 '+(a.photos.length?'Add another photo':'Take a photo')+(photoNeeded(q)&&!a.photos.length?' <span class="req">&nbsp;required</span>':'')+'</button>'+
      '<div class="voice">'+(a.voice?'<audio controls src="'+a.voice.d+'"></audio><button data-vdel="'+esc(q.id)+'" aria-label="Delete voice note">✕</button>'
        :'<button class="rec" data-vrec="'+esc(q.id)+'">🎤 Voice note</button>')+'</div>'+""")
rex(r"""  each\('\[data-p\]',function\(inp\)\{inp\.onchange=function\(e\)\{.*?\n  \};\}\);""",
"""  each('[data-p]',function(b){b.onclick=function(){
    var qid=b.dataset.p, a=ans(qid);
    snap(function(d,t){ var p={t:t,d:d,u:'',n:stampNow()+'_room'+S.room+'_'+qid+'_'+Math.random().toString(36).slice(2,6)+'.jpg'};
      a.photos.push(p); queueUpload(p); saveDraft(); renderCheck(true); });
  };});
  each('[data-draw]',function(b){b.onclick=function(){
    var a=ans(b.dataset.draw), k=+b.dataset.k, p=a.photos[k]=pic(a.photos[k]); b.disabled=true;
    fullOf(p).then(function(src){ b.disabled=false; draw(src,function(d,t){
      p.ver=(p.ver||0)+1; p.d=d; p.t=t; p.u=''; p.fail=0; queueUpload(p); saveDraft(); renderCheck(true); }); })
    .catch(function(){ b.disabled=false; toast('Could not open this photo.'); });
  };});
  each('[data-vrec]',function(b){b.onclick=function(){ var a=ans(b.dataset.vrec);
    recVoice(b,function(v){ a.voice=v; saveDraft(); renderCheck(true); }); };});
  each('[data-vdel]',function(b){b.onclick=function(){ ans(b.dataset.vdel).voice=null; saveDraft(); renderCheck(true); };});""")
rep("""(a.comment?'<div class="meta">'+esc(a.comment)+'</div>':'')+(a.photos.length?""",
    """(a.comment?'<div class="meta">'+esc(a.comment)+'</div>':'')+(a.voice?'<div class="meta">🎤 Voice note '+a.voice.secs+' s</div>':'')+(a.photos.length?""")
rep("""    return chain;
  }).then(function(){
    clearInterval(tick); prog();""", """    QS.forEach(function(q){ var a=ans(q.id); if(sev(q)&&a.voice&&!a.voice.u) chain=chain.then(function(){
      $('st').textContent='Sending voice notes';
      return call('uploadVoice',PIN,b64(a.voice.d),a.voice.type,stampNow()+'_room'+S.room+'_'+q.id+'_voice').then(function(u){ a.voice.u=u; saveDraft(); });
    }); });
    return chain;
  }).then(function(){
    clearInterval(tick); prog();""")
rep("""photos:sev(q)?a.photos.map(function(p){return pic(p).u;}).filter(String):[]}""",
    """photos:sev(q)?a.photos.map(function(p){return pic(p).u;}).filter(String):[],voice:sev(q)&&a.voice?a.voice.u:''}""")

# ---------- issue cards: after photo (camera + drawing), voice playback ----------
rep("""(FORM.photo?'<div class="photos"><img src="'+FORM.photo+'" alt="After photo"></div>':'')""",
    """(FORM.photo?'<div class="photos"><figure><img src="'+FORM.photo+'" alt="After photo"><button class="pen" id="fixdraw" aria-label="Draw on photo">✏️</button></figure></div>':'')""")
rex(r"""'<label class="file">'\+\(FORM\.photo\?'Change after photo':'Take after photo'\)\+(.*?)\+'<input type="file" accept="image/\*" capture="environment" id="fixph"></label>'\+""",
    "'<button class=\"file\" id=\"fixph\">📷 '+(FORM.photo?'Change after photo':'Take after photo')+" + "__REQ__" + "+'</button>'+")
# keep App.html's own "required / optional" wording for the after photo
m = re.search(r"""'<label class="file">'\+\(FORM\.photo\?'Change after photo':'Take after photo'\)\+(.*?)\+'<input type="file" accept="image/\*" capture="environment" id="fixph"></label>'\+""",
              open(SRC, encoding='utf-8').read(), re.S)
rep('__REQ__', m.group(1))
rep("""  var fph=$('fixph'); if(fph) fph.onchange=function(e){ var f=e.target.files[0]; if(!f) return; FORM.comment=$('fixc').value; shrink(f,function(d,t){ FORM.photo=d; FORM.thumb=t; rerender(); }); };""",
"""  var fph=$('fixph'); if(fph) fph.onclick=function(){ FORM.comment=$('fixc').value; snap(function(d,t){ FORM.photo=d; FORM.thumb=t; rerender(); }); };
  var fdr=$('fixdraw'); if(fdr) fdr.onclick=function(){ FORM.comment=$('fixc').value; draw(FORM.photo,function(d,t){ FORM.photo=d; FORM.thumb=t; rerender(); }); };
  each('[data-voice]',function(b){b.onclick=function(){ var id=b.dataset.voice; b.disabled=true; b.textContent='Loading…';
    call('getVoiceData',PIN,id).then(function(d){ VO[id]=d; rerender(); }).catch(function(){ b.disabled=false; b.textContent='Could not load. Tap to retry'; }); };});""")
rep("var ISS=[], PH={}, PHF={}, FORM=null, BUSY={};", "var ISS=[], PH={}, PHF={}, VO={}, FORM=null, BUSY={};")
rep("""    (i.comment?'<div>'+esc(i.comment)+'</div>':'')+
    '<div class="meta">Found by""", """    (i.comment?'<div>'+esc(i.comment)+'</div>':'')+voiceHtml(i)+
    '<div class="meta">Found by""")
rep("function canTeam(i){", """function voiceHtml(i){ return (i.voice||[]).map(function(id){ return '<div class="voice">'+(VO[id]?'<audio controls autoplay src="'+VO[id]+'"></audio>':'<button data-voice="'+esc(id)+'">▶️ Play voice note</button>')+'</div>'; }).join(''); }
function canTeam(i){""")
rep("""function ovRow(i,cells){ return""", """function ovRow(i,cells){ if((i.voice||[]).length) cells=[cells[0]+' <span title="Voice note">🎤</span>'].concat(cells.slice(1)); return""")

# ---------- start ----------
rep("""PIN=read(PIN_KEY);
if(PIN) login(); else askPin();""", "login();")

for bad in ['google.script', 'PIN_KEY', 'capture="environment" multiple', 'id="fixph"></label>']:
    if bad in s: sys.exit('build.py: leftover "%s" in the output' % bad)
open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(s)
print('index.html built from', os.path.relpath(SRC, ROOT))

# Builds tools/harness.html (not published): the Telegram Mini App page (avh-roomcheck/index.html) + the real
# server code (Code.js, Setup.js, Telegram.js) running on fake Google services (mock.js),
# a fake Telegram (signed login data made by tg_sign.js) and a fake camera / microphone.
# Open harness_tg.html?u=kol | loam | venghay (not linked yet) | hk | fo
import os, re, json, subprocess
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); here=os.path.join(ROOT,'..','daily-check','test'); src=os.path.join(here,'..','src')
page=open(os.path.join(ROOT,'index.html')).read()
code='\n'.join(open(os.path.join(src,f)).read() for f in ['Code.js','Setup.js','Telegram.js'])
assert 'globalThis[fn]' in code
code=code.replace('globalThis[fn]','__S[fn]')  # page has its own login(): keep server functions apart
fns=['login','getCheckConfig','uploadPhoto','submitCheck','getInbox','updateIssue','getPhotoData','getPhotoThumbs','getDashboard','uploadVoice','getVoiceData','doPost']
seed=re.search(r'seed=r"""(.*?)"""',open(os.path.join(here,'build.py')).read(),re.S).group(1)
users={'kol':(1001,'Kol'),'loam':(1002,'Loam'),'venghay':(1003,'Venghay'),'hk':(1004,'Sokha'),'fo':(1005,'Dara')}
js=("const {sign}=require('./tg_sign.js');console.log(JSON.stringify({"+
    ",".join("%s:{d:sign({id:%d,first_name:'%s'}),id:%d,n:'%s'}"%(k,v[0],v[1],v[0],v[1]) for k,v in users.items())+"}))")
tg=json.loads(subprocess.check_output(['node','-e',js],cwd=here))
seed_tg=seed+r"""
PropertiesService.getScriptProperties().setProperty('TG_BOT_TOKEN','123456:TEST-TOKEN');
ensureColumn_('Staff','Telegram ID');
var st2=readTable_('Staff'); var ids={'Kol Koy':'1001','Loam Phanna':'1002','Housekeeping Dept':'1004','Front Office Dept':'1005'};
st2.forEach(function(s){ if(ids[s['Staff name']]) setCells_('Staff',s._row,{'Telegram ID':ids[s['Staff name']]}); }); clearTableCache_();
"""
sha=r"""
/* tiny SHA-256 / HMAC for the fake Utilities.computeHmacSha256Signature */
function __sha256(b){var K=[],H=[],i,j;function p(n){for(var f=2;f*f<=n;f++)if(n%f==0)return 0;return 1;}
 function fr(x){return (x-Math.floor(x))*4294967296|0;}for(var n=2,c=0;c<64;n++)if(p(n)){if(c<8)H[c]=fr(Math.pow(n,1/2));K[c++]=fr(Math.pow(n,1/3));}
 var m=b.slice(),l=m.length*8;m.push(128);while(m.length%64!=56)m.push(0);for(i=7;i>=0;i--)m.push(i>3?0:(l>>>(i*8))&255);
 for(i=0;i<m.length;i+=64){var w=[],a=H.slice();for(j=0;j<64;j++){if(j<16)w[j]=m[i+4*j]<<24|m[i+4*j+1]<<16|m[i+4*j+2]<<8|m[i+4*j+3];
  else{var x=w[j-15],y=w[j-2];w[j]=(((x>>>7|x<<25)^(x>>>18|x<<14)^x>>>3)+w[j-16]+((y>>>17|y<<15)^(y>>>19|y<<13)^y>>>10)+w[j-7])|0;}
  var e=a[4],t1=a[7]+((e>>>6|e<<26)^(e>>>11|e<<21)^(e>>>25|e<<7))+((e&a[5])^(~e&a[6]))+K[j]+w[j],A=a[0],t2=((A>>>2|A<<30)^(A>>>13|A<<19)^(A>>>22|A<<10))+((A&a[1])^(A&a[2])^(a[1]&a[2]));
  a=[(t1+t2)|0,a[0],a[1],a[2],(a[3]+t1)|0,a[4],a[5],a[6]];}for(j=0;j<8;j++)H[j]=(H[j]+a[j])|0;}
 var o=[];H.forEach(function(h){o.push(h>>>24&255,h>>>16&255,h>>>8&255,h&255);});return o;}
function __hmac(v,k){k=k.map(function(x){return x&255;});v=v.map(function(x){return x&255;});if(k.length>64)k=__sha256(k);while(k.length<64)k.push(0);
 return __sha256(k.map(function(x){return x^0x5c;}).concat(__sha256(k.map(function(x){return x^0x36;}).concat(v))));}
Utilities.computeHmacSha256Signature=__hmac;
var __nb=Utilities.newBlob;Utilities.newBlob=function(b,t,n){var o=__nb(b,t,n);o.getBytes=function(){return Array.from(new TextEncoder().encode(String(b)));};return o;};
window.ContentService={MimeType:{JSON:'json'},createTextOutput:function(t){return {setMimeType:function(){return this;},getContent:function(){return t;}};}};
"""
fake=r"""
var __TG=%s, __u=new URLSearchParams(location.search).get('u')||'kol', __me=__TG[__u];
window.Telegram={WebApp:{initData:__me.d,initDataUnsafe:{user:{id:__me.id,first_name:__me.n},start_param:new URLSearchParams(location.search).get('startapp')||''},
  platform:'harness',version:'9.6',ready:function(){},expand:function(){},disableVerticalSwipes:function(){}}};
/* fetch to the API runs the real doPost */
var __f=window.fetch;window.fetch=function(u,o){ if(String(u).indexOf('script.google.com/macros')<0) return __f(u,o);
  return new Promise(function(res){ setTimeout(function(){ var t=__srv.doPost({postData:{contents:o.body}}).getContent(); window.__calls=(window.__calls||[]).concat(JSON.parse(o.body).fn);
    res({json:function(){return Promise.resolve(JSON.parse(t));}}); },40); }); };
/* fake camera (moving picture) and microphone (beep) */
navigator.mediaDevices=navigator.mediaDevices||{};
navigator.mediaDevices.getUserMedia=function(c){ if(c.video){ var cv=document.createElement('canvas');cv.width=640;cv.height=480;var x=cv.getContext('2d'),n=0;
    setInterval(function(){n++;x.fillStyle='#6a8';x.fillRect(0,0,640,480);x.fillStyle='#fff';x.font='40px sans-serif';x.fillText('Room photo '+n,120,250);},100); return Promise.resolve(cv.captureStream(15)); }
  var ac=new AudioContext(),os=ac.createOscillator(),d=ac.createMediaStreamDestination();os.connect(d);os.start();return Promise.resolve(d.stream); };
""" % json.dumps(tg)
mock=open(os.path.join(here,'mock.js')).read().replace("getContentType:function(){return 'image/jpeg';}","getContentType:function(){return (files[id]||{}).t||'image/jpeg';}")
wrapped='window.__srv=(function(){\n'+code+'\n'+sha.replace('Utilities.','Utilities.')+seed_tg+'\n'+'var __S={'+','.join(f+':'+f for f in fns)+'};'+'\nreturn {'+','.join(f+':'+f for f in fns)+'};})();'
page=page.replace('<script src="https://telegram.org/js/telegram-web-app.js"></script>\n','')
marker='<script>\n/* ---------- shared'
assert marker in page
inj='<script>'+mock+'</script>\n<script>'+sha+'</script>\n<script>'+wrapped+'</script>\n<script>'+fake+'</script>\n'
page=page.replace(marker,inj+marker,1)
open(os.path.join(ROOT,'tools','harness.html'),'w').write(page)
print('built harness_tg.html')

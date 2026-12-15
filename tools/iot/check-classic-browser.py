#!/usr/bin/env python3
"""Opt-in real Windows Edge DOM check; mocked AJAX, no router or HTTP server."""
import ast
import base64
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

here=Path(__file__).resolve().parent
# Reuse the existing, reviewed Edge/CDP lifecycle without executing its Modern
# fixture or changing Modern sources. Refuse controller drift before launch.
tree=ast.parse((here.parent/'webui-preview/check_page04_browser.py').read_text())
ps=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign)
        and any(isinstance(t,ast.Name) and t.id=='ps' for t in n.targets))
assert ps.count(' $reports=@()')==1 and ps.count(" $null=Call-Cdp 'Browser.close'")==1
prefix=ps[:ps.index(' $reports=@()')]
suffix=ps[ps.index(" $null=Call-Cdp 'Browser.close'"):]
html='''<!doctype html><meta charset="utf-8"><title>Classic IoT browser fixture</title>
<div id="TopBanner"><button id="commit_btn">Commit</button><a id="wifi5_b">5GHz</a><a id="wifi5_b_g">Guest5</a></div>
<div id="subMenu"></div><div><div id="tabMenu"></div></div>
'''+(here/'classic-config-form.html').read_text()+'''
<script>window.testErrors=[];window.addEventListener('error',e=>testErrors.push(e.message));
window.confirm=()=>true;window.calls=[];window.timers=[];
window.setTimeout=(fn,delay)=>{if(!delay){fn();return 0;}timers.push(fn);return timers.length;};
window.jQuery={ajax:c=>calls.push(c)};</script>
<script>'''+(here/'classic-config.js').read_text()+'''</script><script>
wrIotConfig.init();</script><script>'''+(here/'classic-navigation.js').read_text()+'''</script>'''
expression=r'''
(async()=>{
 const assert=(v,m)=>{if(!v)throw new Error(m)},id=n=>document.getElementById('iot-'+n);
 for(let i=0;i<50&&!document.getElementById('wr-classic-iot-menu');i++)await new Promise(r=>setTimeout(r,50));
 assert(document.getElementById('wr-classic-iot-menu'),'navigation mounted');
 assert(document.getElementById('wifi_iot_b')&&!document.getElementById('wifi_iot_b_g'),'IoT shortcut only in Main');
 assert(document.getElementById('wifi5_b')&&document.getElementById('wifi5_b_g'),'original shortcuts retained');
 assert(id('ram').disabled&&id('refresh').disabled&&calls.length===1,'automatic profile read only');
 function load(configured=true,flash=false,resume=false){
  if(!resume)(flash?document.getElementById('commit_btn'):id('refresh')).click();let c=calls.shift();assert(c.url==='/wr_iot_token.cgi','token read');c.success({token:'a'.repeat(32)});
  c=calls.shift();assert(c.url==='/wr_iot_view.cgi'&&c.type==='POST','guarded view POST');
  c.success({revision:'b'.repeat(32),configured,enabled:false,key_present:configured,ssid:configured?'<img src=x>':'',gateway:configured?'192.168.50.1':'',mask:configured?'255.255.255.0':'',first:configured?'192.168.50.20':'',last:configured?'192.168.50.200':''});
 }
 const results=[];
 for(const mode of ['ram','save']){
  load(true,false,mode==='ram');assert(id('ssid').value==='<img src=x>'&&!document.querySelector('img'),'SSID remains text');
  assert(id('password').disabled,'KEEP hides key');
  if(mode==='save') load(true,true); else {id('ram').click();load(true,false,true);}const c=calls.shift();assert(c.url==='/wr_iot_edit_'+mode+'.cgi'&&c.type==='POST','endpoint mode');
  assert(c.data.wr_iot_request_psk===''&&c.data.revision==='b'.repeat(32)&&c.data.key_action==='keep','KEEP request');
  (mode==='save'?document.getElementById('commit_btn'):id('ram')).click();assert(calls.length===0,'disabled button cannot resubmit');
  c.success({accepted:true,id:'c'.repeat(32)});const poll=calls.shift();assert(poll.url==='/wr_iot_result.cgi','queued status only');
  poll.success({id:'c'.repeat(32),state:mode==='save'?'saved_in_flash':'stored_in_ram'});
  if(mode==='ram') load(true,false,true);
  assert(id('password').value===''&&id('ram').disabled===(mode==='save')&&!id('refresh').disabled,'terminal readback and secret cleared');results.push(mode);
 }
 load(false);assert(id('action').value==='replace'&&!id('password').disabled,'first configuration requires key');
 id('password').value='fixture-password';id('ram').click();load(false,false,true);const replace=calls.shift();
 assert(replace.data.wr_iot_request_psk==='fixture-password','replacement intent');replace.error();
 assert(replace.data.wr_iot_request_psk===''&&id('password').value===''&&!calls.length,'uncertain submission wipes key and never retries');
 load(true,true);calls.shift().success({accepted:true,id:'d'.repeat(32)});
 calls.shift().success({id:'d'.repeat(32),state:'recovery_required'});
 assert(!calls.length&&timers.length===1&&id('message').textContent.includes('RC ще перевіряє'),
        'recovery status keeps waiting on the same request');
 timers.shift()();let recoveryPoll=calls.shift();
 assert(recoveryPoll.url==='/wr_iot_result.cgi'&&recoveryPoll.data.id==='d'.repeat(32),'recovery polls same request ID');
 recoveryPoll.success({id:'d'.repeat(32),state:'saved_in_flash'});
 assert(id('message').textContent.includes('flash')&&!calls.length&&!timers.length,'same request reaches flash result');
 load();assert(!id('on')&&!id('off')&&id('settings').hidden,'single switch and Apply only');
 id('enabled').click();assert(!id('settings').hidden,'ON reveals settings');
 id('ram').click();load(true,false,true);const toggle=calls.shift();
 assert(toggle.url==='/wr_iot_edit_runtime.cgi'&&toggle.data.wr_iot_request_enable==='1','Apply sends runtime ON');
 toggle.success({accepted:true,id:'e'.repeat(32)});
 calls.shift().success({id:'e'.repeat(32),state:'recovery_required'});
 assert(!calls.length&&timers.length===1,'recovery toggle remains pending without resubmitting');
 timers.shift()();recoveryPoll=calls.shift();
 assert(recoveryPoll.url==='/wr_iot_result.cgi'&&recoveryPoll.data.id==='e'.repeat(32),'toggle polls same request ID');
 recoveryPoll.success({id:'e'.repeat(32),state:'applied'});
 load(true,false,true);
 const savedToggle=calls.shift();
 assert(savedToggle.url==='/wr_iot_edit_ram.cgi'&&savedToggle.data.wr_iot_request_enable==='1',
        'confirmed runtime toggle stores desired state once');
 savedToggle.success({error:'invalid_request'});
 assert(!calls.length&&!timers.length,'no repeated runtime submission');
 const clock=Date.now;load();id('ssid').value='Draft retained';
 Date.now=()=>clock()+110001;id('ram').click();load(true,false,true);Date.now=clock;
 const renewed=calls.shift();
 assert(renewed.url==='/wr_iot_edit_ram.cgi'&&renewed.data.wr_iot_request_ssid==='Draft retained','renewed lease saves draft');
 renewed.error();
 assert(!testErrors.length,'no page errors');
 return {browser:navigator.userAgent,modes:results,runtimeModes:['on'],navigation:true,secretWiped:true,automaticRetry:false,expiryRenewed:true,pageErrors:testErrors,
         scope:'Real Edge DOM with actual form/config/navigation assets; AJAX and SDK frame are fixtures, no native HTTP/RC or device acceptance'};
})()
'''
middle=r'''
 $null=Call-Cdp 'Network.enable' @{}
 $null=Call-Cdp 'Network.setBlockedURLs' @{urls=@('*')}
 $tree=Call-Cdp 'Page.getFrameTree' @{}
 $html=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('HTML_BASE64'))
 $null=Call-Cdp 'Page.setDocumentContent' @{frameId=$tree.frameTree.frame.id;html=$html}
 $expression=@'
EXPRESSION
'@
 $result=Call-Cdp 'Runtime.evaluate' @{expression=$expression;returnByValue=$true;awaitPromise=$true}
 if($result.exceptionDetails){throw ($result.exceptionDetails|ConvertTo-Json -Depth 10)}
 Write-Output ('IOT_BROWSER_RESULT '+($result.result.value|ConvertTo-Json -Depth 20 -Compress))
'''
phase=Path(tempfile.mkdtemp(prefix='wr-iot-browser-',dir='/mnt/c/Users/ANDRZEJ/AppData/Local/Temp'))
profile=phase/'profile';profile.mkdir()
win=lambda p:subprocess.check_output(['wslpath','-w',str(p)],text=True).strip()
script=(prefix+middle+suffix).replace('PROFILE_PATH',win(profile)).replace('HTML_BASE64',base64.b64encode(html.encode()).decode()).replace('EXPRESSION',expression)
path=phase/'check.ps1';path.write_text(script,encoding='utf-8-sig')
completed=False
try:
 result=subprocess.run(['/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe','-NoProfile','-File',win(path)],capture_output=True,text=True,timeout=60)
 if result.returncode:raise RuntimeError(result.stderr[-5000:]+result.stdout[-1000:])
 rows=[line[len('IOT_BROWSER_RESULT '):] for line in result.stdout.splitlines() if line.startswith('IOT_BROWSER_RESULT ')]
 if len(rows)!=1:raise RuntimeError('Missing unique browser result: '+result.stdout[-1500:])
 report=json.loads(rows[0]);assert report['modes']==['ram','save'] and not report['pageErrors']
 completed=True;print(json.dumps(report,ensure_ascii=False))
finally:
 if completed:
  shutil.rmtree(phase);assert not phase.exists()
  print('Removed owned browser profile and temporary script')
 else:print('Browser attempt failed; retain profile until process lifetime is checked:',phase)

'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const script=fs.readFileSync(process.argv[2],'utf8');
const tick=()=>new Promise(resolve=>setImmediate(resolve));
const settle=async()=>{for(let i=0;i<60;i++){await tick();await new Promise(r=>setTimeout(r,1));}};
(async()=>{
 // ram: new name while off: RAM, then a 2.4 GHz restart loads it (radio polls fast-forwarded).
 // runtime: switching on stores in RAM, then turns the network on.
 for(const scenario of ['ram','runtime']){
  const nodes={};let section,requests=[],kind='',server={enabled:false,ssid:'IoT <stored>',gateway:'192.168.50.1',mask:'255.255.255.0',first:'192.168.50.20',last:'192.168.50.200'};
  const token='a'.repeat(32),revision='b'.repeat(32),id='c'.repeat(32);let transactionId=id;
  const panel={append(node){section=node;}};
  let fail=false;
  let radio=-1,restarts=0;
  const fast=(fn,ms)=>setTimeout(fn,ms===1000?0:ms);
  const window={setTimeout:fast};
  vm.runInNewContext(script,{window,document:{createElement(){return {set innerHTML(html){
    for(const match of html.matchAll(/id="([^"]+)"/g))nodes[match[1]]={value:match[1]==='iot-action'?'keep':'',checked:false,disabled:false,textContent:''};
   },querySelector(sel){return nodes[sel.slice(1)];}};}},AbortController,URLSearchParams,setTimeout,clearTimeout,
   fetch:async(url,options)=>{
    requests.push({url,options});assert.equal(options.credentials,'same-origin');assert.equal(options.cache,'no-store');
    const radioRoute=url.startsWith('/wr_iot_radio_');
    if(options.method==='POST'&&process.argv[3]&&process.argv[4]!=='--handlers'&&!radioRoute){
     const checked=require('node:child_process').spawnSync(process.argv[3],
       [url,options.headers['Content-Type'],options.body,token],{encoding:'utf8'});
     assert.equal(checked.status,0,'native HTTP input rejected '+url+': '+checked.stderr);
    }
    if(fail)throw Error('lost');
    let result;
    if(url==='/wr_iot_token.cgi')result={token};
    else if(url==='/wr_iot_view.cgi'){
     assert.equal(options.method,'POST');assert.equal(new URLSearchParams(options.body).get('token'),token);
     const {enabled,...fields}=server;
     result={revision,configured:true,enabled,key_present:true,...fields};
    }else if(url.startsWith('/wr_iot_edit_')){
     const body=new URLSearchParams(options.body);
     kind=url.slice('/wr_iot_edit_'.length,-'.cgi'.length);
     assert.equal(body.get('revision'),revision);assert.equal(body.get('key_action'),'keep');
     assert.equal(body.get('wr_iot_request_psk'),'');
     server.ssid=body.get('wr_iot_request_ssid');
     if(kind==='ram')server.enabled=body.get('wr_iot_request_enable')==='1';
     result={accepted:true,id};
    }else if(url==='/wr_iot_radio_restart.cgi'){assert.equal(new URLSearchParams(options.body).get('token'),token);restarts++;radio=0;result={accepted:true};}
    else if(url.startsWith('/wr_iot_radio_state.cgi')){assert(radio>=0);radio++;result={main:radio!==1,iot:server.enabled&&radio>1};}
    else if(url==='/wr_iot_result.cgi?id='+transactionId)result={id:transactionId,state:kind==='runtime'?'applied':kind==='save'?'saved_in_flash':'stored_in_ram'};
    else throw Error('Unexpected route '+url);
    if(process.argv[4]==='--handlers'&&!radioRoute){
     const native=require('node:child_process').spawnSync(process.argv[3],
      [url,options.headers?.['Content-Type']||'',options.body||'',token,server.ssid,
       url==='/wr_iot_view.cgi'?(server.enabled?'on':'off'):kind||'ram'],{encoding:'utf8'});
     assert.equal(native.status,0,'native HTTP handler failed: '+native.stderr);
     result=JSON.parse(native.stdout);
     if(url.startsWith('/wr_iot_edit_')){
      assert.equal(result.accepted,true);
      assert.match(result.id,/^[0-9a-f]{32}$/);
      transactionId=result.id;
     }
    }
    return {ok:true,json:async()=>result};
   }});
  window.wrModernIot.render(panel);
  assert(nodes['iot-ram'].disabled);assert.equal(requests.length,1);
  await settle();
  assert.equal(nodes['iot-ssid'].value,'IoT <stored>');assert.equal(nodes['iot-password'].value,'');
  assert(!nodes['iot-ram'].disabled);
  if(scenario==='ram')nodes['iot-ssid'].value='IoT changed & <value>';
  else nodes['iot-enabled'].checked=true;
  nodes['iot-ram'].onclick();
  const same=section;window.wrModernIot.render(panel);assert.equal(section,same);
  nodes['iot-ram'].onclick();
  await settle();
  const writes=requests.filter(r=>r.url.startsWith('/wr_iot_edit_')).map(r=>r.url);
  assert.deepEqual(writes,scenario==='ram'?['/wr_iot_edit_ram.cgi']:['/wr_iot_edit_ram.cgi','/wr_iot_edit_runtime.cgi']);
  // After the first load the result is shown once, next to Apply.
  assert.equal(nodes['iot-message'].textContent,'');
  assert(nodes['iot-write-message'].textContent.startsWith(scenario==='runtime'?'Застосовано. Мережа IoT увімкнена.':'Застосовано. Нові назву чи пароль IoT завантажено'),nodes['iot-write-message'].textContent);
  assert.equal(restarts,scenario==='ram'?1:0);
  assert.equal(server.ssid,scenario==='ram'?'IoT changed & <value>':'IoT <stored>');
  assert.equal(nodes['iot-ssid'].value,server.ssid);assert.equal(nodes['iot-password'].value,'');
  // Lost network: one attempt per click, no automatic retry.
  nodes['iot-ssid'].value='IoT lost';fail=true;
  const before=requests.length;nodes['iot-ram'].onclick();await settle();
  assert.equal(requests.length,before+1);assert(!nodes['iot-ram'].disabled);
  assert(!requests.slice(before).some(r=>r.url.startsWith('/wr_iot_edit_')));
 }
 console.log('PASS Modern IoT generated controller: real route names, token/revision, RAM write then runtime switch, result polling, saved-value reread, route-switch retention, single send, network-loss refusal without retry; native mailbox covered by sibling handler fixture');
})().catch(e=>{console.error(e);process.exitCode=1;});

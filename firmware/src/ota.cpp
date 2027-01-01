#include "ota.h"

#include <ArduinoOTA.h>
#include <ESPmDNS.h>
#include <LittleFS.h>
#include <Update.h>
#include <WebServer.h>
#include <WiFi.h>
#include <esp_ota_ops.h>

#include "config.h"
#include "control.h"
#include "scanner.h"
#include "settings.h"
#include "status.h"
#include "wifi_setup.h"

namespace {

WebServer server(OTA_WEB_PORT);
OtaHooks hooks{};

volatile bool in_progress = false;
bool upload_authorized = false;
bool upload_refused = false;
int upload_command = U_FLASH;

// ------------------------------------------------------------
//  Page unique
// ------------------------------------------------------------
const char kIndexHtml[] PROGMEM = R"HTML(<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Scanner 3D LiDAR</title>
<style>
:root{color-scheme:light dark;
--fond:light-dark(#f6f5f2,#1b1d1f);--carte:light-dark(#fff,#25282b);--survol:light-dark(#eae8e3,#2e3236);--trait:light-dark(#dcd9d2,#3a3e43);
--texte:light-dark(#22252a,#eceae5);--doux:light-dark(#62656b,#a3a7ac);--accent:light-dark(#b4480f,#f0935a);--sur:light-dark(#fff,#23140b);--voile:light-dark(#f7e6dc,#3c2a20);
--bon:light-dark(#1f7a4d,#62c493);--alerte:light-dark(#8a5a00,#e9b949);--mal:light-dark(#b3261e,#ff8f84)}
*{box-sizing:border-box}[hidden]{display:none!important}
body{margin:0;background:var(--fond);color:var(--texte);font:16px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
header,main{max-width:940px;margin:0 auto;padding:0 16px}
header{display:flex;flex-wrap:wrap;gap:2px 16px;align-items:baseline;justify-content:space-between;padding-top:18px;padding-bottom:14px}
h1{margin:0;font-size:19px}h2{margin:0;font-size:16px}
small,.aide{color:var(--doux);font-size:14px}.aide{margin:0 0 14px}
main{display:grid;gap:14px;padding-bottom:40px;align-items:start}
@media(min-width:780px){main{grid-template-columns:minmax(0,1.25fr) minmax(0,1fr)}.large{grid-column:1/-1}}
section,details.bloc{background:var(--carte);border-radius:14px;min-width:0}section{padding:20px}
button,input{font:inherit;color:inherit}
button{min-height:44px;padding:9px 16px;border:0;border-radius:10px;cursor:pointer;background:var(--survol);font-weight:600}
button:hover:not(:disabled){filter:brightness(.96)}button:disabled{opacity:.45;cursor:default}
button.p{background:var(--accent);color:var(--sur)}button.urg{background:none;box-shadow:inset 0 0 0 1.5px var(--mal);color:var(--mal)}button.urg.vif{background:#b3261e;box-shadow:none;color:#fff}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.rang{display:flex;flex-wrap:wrap;gap:10px}
.msg{margin:12px 0 0;font-size:14px;overflow-wrap:anywhere}.msg:empty{display:none}.ok{color:var(--bon)}.err{color:var(--mal)}.warn{color:var(--alerte)}

#titre{font-size:26px;font-weight:700;line-height:1.2;margin:0;letter-spacing:-.01em}#sous{margin:4px 0 0;color:var(--doux);min-height:1.45em}
#pct{float:right;font-size:26px;font-weight:700;line-height:1.2;font-variant-numeric:tabular-nums}
.barre{height:8px;margin-top:14px;border-radius:4px;background:var(--survol);overflow:hidden}.barre i{display:block;height:100%;width:0;border-radius:4px;background:var(--accent);transition:width .9s linear}
#note{margin:14px 0 0;padding:11px 14px;border-radius:10px;background:var(--voile)}
fieldset{border:0;margin:20px 0 0;padding:0;min-width:0}legend{padding:0;margin-bottom:8px;font-size:14px;color:var(--doux)}
.choix{display:grid;grid-template-columns:repeat(3,1fr);gap:4px;padding:4px;border-radius:12px;background:var(--survol)}
.choix button{display:block;padding:8px 4px;background:none;font-weight:600;line-height:1.3}.choix small{display:block;font-weight:400;font-size:13px}
.choix [aria-pressed=true]{background:var(--carte);box-shadow:0 1px 4px #0003;color:var(--accent)}
#act{margin-top:18px;display:grid;gap:10px}#act .p{min-height:54px;font-size:18px}#act div{display:grid;grid-template-columns:1fr auto;gap:10px}#act div button{white-space:nowrap;min-height:50px}#act div:has([hidden]){grid-template-columns:1fr}

#sens{margin-top:14px}#sens p{margin:0 0 10px}#sens ol{margin:0 0 16px;padding-left:22px}#sens li{margin:4px 0}#sens .p{width:100%;min-height:54px;font-size:18px}.deux{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:10px}.deux i{display:block;font-size:34px;line-height:1.1;font-style:normal}
#sante{list-style:none;margin:10px 0 0;padding:0}#sante li{display:flex;gap:10px;align-items:baseline;padding:10px 0;border-top:1px solid var(--trait)}#sante li:first-child{border:0}
#sante i{flex:none;width:10px;height:10px;border-radius:50%;background:var(--doux)}#sante .ok i{background:var(--bon)}#sante .warn i{background:var(--alerte);border-radius:2px}#sante .err i{background:var(--mal);border-radius:2px;rotate:45deg}
#sante b{font-weight:600;color:var(--texte)}#sante span{margin-left:auto;text-align:right;color:var(--doux);font-size:15px;font-variant-numeric:tabular-nums}#sante .err span{color:var(--mal)}#sante .warn span{color:var(--alerte)}

.bloc>summary{display:flex;gap:12px;align-items:center;padding:15px 20px;cursor:pointer;list-style:none;border-radius:14px}.bloc>summary::-webkit-details-marker{display:none}
.bloc>summary::before{content:"";flex:none;width:7px;height:7px;border:solid var(--doux);border-width:0 2px 2px 0;rotate:-45deg;transition:rotate .15s}.bloc[open]>summary::before{rotate:45deg}
.bloc>summary span{margin-left:auto;color:var(--doux);font-size:14px;text-align:right;min-width:0;overflow-wrap:anywhere}.bloc>div{padding:2px 20px 20px}
.champs{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:14px;margin-bottom:16px;align-items:end}
label.champ{display:block;font-size:14px;color:var(--doux)}label.champ input{display:block;width:100%;margin-top:5px;padding:10px 12px;font-size:16px;color:var(--texte);background:var(--fond);border:1px solid var(--doux);border-radius:9px}
dl{display:grid;grid-template-columns:auto 1fr;gap:7px 18px;margin:0;font-size:15px;font-variant-numeric:tabular-nums}dt{color:var(--doux)}dd{margin:0;text-align:right;overflow-wrap:anywhere}
.depot{display:block;padding:18px;border:1.5px dashed var(--doux);border-radius:12px;text-align:center;cursor:pointer;margin-bottom:12px}.depot:hover,.depot.vise{border-color:var(--accent);background:var(--voile)}
.depot:focus-within{outline:2px solid var(--accent);outline-offset:2px}.depot input{position:absolute;opacity:0;width:1px;height:1px}.depot b{display:block;color:var(--accent);overflow-wrap:anywhere}
.avance{margin-top:20px}.avance summary{cursor:pointer;color:var(--doux);font-size:14px;margin-bottom:12px}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
</style>
</head>
<body>
<header><h1>Scanner 3D LiDAR</h1><small id="ident">Connexion…</small></header>
<main>
<section aria-label="Scan">
  <div role="status"><span id="pct"></span><p id="titre">Connexion…</p><p id="sous"></p></div>
  <div class="barre" id="barre" hidden><i id="rempli"></i></div>
  <p id="note" hidden></p>
  <fieldset id="qualite"><legend>Qualité du scan</legend>
    <div class="choix" id="presets"><button type="button" data-v="4">Rapide<small></small></button><button type="button" data-v="2">Normal<small></small></button><button type="button" data-v="1">Fin<small></small></button></div>
  </fieldset>
  <div id="sens" hidden>
    <div id="sens1"><p>Le moteur peut tourner à l'envers selon le branchement de ses fils. Ce contrôle se fait une seule fois.</p>
      <ol><li>Écartez la tête du fin de course, à la main, d'au moins trois doigts.</li><li>Regardez-la <b>de dessus</b>. Elle va tourner très peu (10°).</li></ol>
      <button class="p" id="senst">Tester le sens</button></div>
    <div id="sens2"><p><b>Vue de dessus, dans quel sens la tête a-t-elle tourné ?</b></p>
      <div class="deux"><button data-s="cw"><i>↻</i>Comme une montre</button><button data-s="ccw"><i>↺</i>Sens inverse</button></div>
      <div class="deux"><button data-s="none">Elle n'a pas tourné</button><button id="sensr">Refaire l'essai</button></div></div></div>
  <div id="act"><button class="p" id="start">Lancer le scan</button>
    <div><button id="stop" hidden>Arrêter</button><button class="urg" id="estop">Arrêt d'urgence</button></div></div>
  <p class="msg" id="essaimsg" role="status"></p>
  <p class="msg" id="cmdmsg" role="alert"></p>
</section>

<section>
  <h2>État du matériel</h2>
  <ul id="sante">
    <li id="s_vin"><i></i><b>Alimentation</b><span>…</span></li>
    <li id="s_lidar"><i></i><b>LiDAR</b><span>…</span></li>
    <li id="s_mot"><i></i><b>Moteur</b><span>…</span></li>
    <li id="s_imu"><i></i><b>Niveau</b><span>…</span></li>
    <li id="s_wifi"><i></i><b>Wi-Fi</b><span>…</span></li>
  </ul>
</section>

<details class="bloc large"><summary><h2>Station de réception</h2><span id="r_host"></span></summary><div>
  <p class="aide">Machine qui reçoit les points, sur le port UDP <span id="hostport">…</span>. Pris en compte tout de suite.</p>
  <form id="hostform"><div class="champs"><label class="champ">Adresse IPv4<input name="udp_host" required inputmode="decimal" autocomplete="off" maxlength="15" placeholder="192.168.1.100"></label></div>
    <div class="rang"><button type="submit">Enregistrer</button></div></form>
  <p class="msg" id="hostmsg" role="alert"></p>
  <p class="aide" style="margin:20px 0 10px"><b>Tester l'envoi.</b> Le scanner envoie pendant 20 s une pièce fictive, sans moteur ni LiDAR. Envoyez-la vue de deux positions pour essayer aussi l'assemblage sur la station.</p>
  <div class="rang"><button type="button" id="essai">Tester la position 1</button><button type="button" id="essai2">Tester la position 2</button></div>
</div></details>

<details class="bloc large"><summary><h2>Réglages du scan</h2><span id="r_set"></span></summary><div>
  <form id="setform"><div class="champs">
    <label class="champ">Vitesse de balayage (°/s)<input name="speed" type="number" step="0.1" min="0.5" max="10" required></label>
    <label class="champ">Angle balayé (°)<input name="end_deg" type="number" step="1" min="10" max="180" required></label>
    <label class="champ">Fréquence du LiDAR (Hz)<input name="lidar_hz" type="number" step="0.1" min="5" max="13" required></label>
    <label class="champ">Courant pendant le scan (mA)<input name="i_scan" type="number" step="10" min="200" max="1200" required></label>
    <label class="champ">Courant de prise de référence (mA)<input name="i_home" type="number" step="10" min="100" max="800" required></label>
  </div><div class="rang"><button type="submit">Enregistrer</button><button type="button" id="defaults">Valeurs d'usine</button></div></form>
  <p class="msg" id="setmsg" role="alert"></p>
</div></details>

<details class="bloc large"><summary><h2>Mesures détaillées</h2></summary><div><div class="champs" style="grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:20px 40px;margin:0;align-items:start">
  <dl><dt>Gravité, pour g_zero</dt><dd id="imu_g">…</dd><dt>Norme</dt><dd id="imu_mag">…</dd><dt>Tangage / roulis</dt><dd id="imu_angles">…</dd><dt>Référence du scan</dt><dd id="imu_ref">…</dd><dt>Écart depuis la référence</dt><dd id="imu_tilt">…</dd></dl>
  <dl><dt>Angle de la tête</dt><dd id="psi">…</dd><dt>Trames du LiDAR</dt><dd id="crc">…</dd><dt>Charge du moteur</dt><dd id="sg">…</dd><dt>Points en attente</dt><dd id="queue">…</dd><dt>Paquets envoyés</dt><dd id="paq">…</dd><dt>Points perdus</dt><dd id="lost">…</dd><dt>Mémoire libre</dt><dd id="heap">…</dd><dt>Allumé depuis</dt><dd id="up">…</dd></dl>
</div></div></details>

<details class="bloc large"><summary><h2>Maintenance et mise à jour</h2><span id="r_ver"></span></summary><div>
  <div class="rang"><button id="rehome">Refaire la référence</button><button id="sensb">Vérifier le sens du moteur</button><button id="reboot">Redémarrer le scanner</button></div>
  <p class="aide" style="margin:8px 0 22px">La prise de référence fait tourner la tête jusqu'au fin de course. Chaque scan la refait.</p>
  <label class="depot" id="drop"><input type="file" id="file" accept=".bin"><b id="fname">Choisir un firmware</b><small>ou déposer firmware.bin ici</small></label>
  <button id="flash" disabled>Installer le firmware</button>
  <div class="barre" id="bar" hidden><i id="fill"></i></div><p class="msg" id="otamsg" role="alert"></p>
  <details class="avance"><summary>Système de fichiers (rarement utile)</summary>
    <label class="depot" id="dropfs"><input type="file" id="filefs" accept=".bin"><b id="fnamefs">Choisir une image</b><small>ou déposer littlefs.bin ici</small></label>
    <button id="flashfs" disabled>Installer l'image</button>
    <div class="barre" id="barfs" hidden><i id="fillfs"></i></div><p class="msg" id="otamsgfs" role="alert"></p>
  </details>
</div></details>
</main>
<script>
const $=id=>document.getElementById(id),form=$('setform'),hostform=$('hostform'),presets=[...$('presets').children];
const nf=(x,n)=>x.toLocaleString('fr-FR',{minimumFractionDigits:n,maximumFractionDigits:n});
let last=null,missed=0,dit='';
function setMsg(id,text,cls){const e=$(id);e.textContent=text||'';e.className='msg '+(cls||'')}
function duree(s){s=Math.round(s);return s<60?s+' s':s<3600?Math.floor(s/60)+' min'+(s%60?' '+String(s%60).padStart(2,'0'):''):Math.floor(s/3600)+' h '+String(Math.floor(s%3600/60)).padStart(2,'0')}
async function api(path,opts){
  const r=await fetch(path,{...opts,headers:{'X-Lidar':'1',...opts?.headers}}),t=await r.text();
  let j=null;try{j=JSON.parse(t)}catch(e){}
  if(!r.ok)throw new Error((j&&j.error)||t||r.status);
  return j||{ok:true};
}
const poster=(path,o)=>api(path,{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:new URLSearchParams(o)});

const PHASES={levelling:['Mise à niveau','Ne touchez pas au trépied'],homing:['Prise de référence','La tête cherche son point de départ'],
  spinup:['Contrôle du LiDAR','Vitesse et qualité des mesures'],scanning:['Scan en cours','Ne touchez pas au trépied'],returning:['Retour au départ','Le scan est terminé et envoyé'],testing:['Test d’envoi','Mesures fictives, le moteur ne tourne pas'],dirtest:['Essai du sens','Regardez la tête de dessus']};
function ligne(id,cls,txt){const e=$(id);e.className=cls;e.lastChild.textContent=txt}
function penche(d){const n=Math.hypot(d.imu_gx,d.imu_gy,d.imu_gz);return n?Math.acos(Math.min(1,Math.abs(d.imu_gz)/n))*57.2958:0}
function sante(d){
  const v=d.vin_v>=10.5;
  ligne('s_vin',v?'ok':'err',v?nf(d.vin_v,1)+' V':'pas de 12 V');
  if(d.hw_lidar_ok)ligne('s_lidar','ok',nf(d.lidar_hz_meas,1)+' Hz');
  else if(d.hw_lidar_crc_pct<0)ligne('s_lidar',d.hw_lidar_warn?'warn':'err',d.hw_lidar_warn?'démarrage…':'aucune donnée');
  else ligne('s_lidar','warn',d.hw_lidar_crc_pct<95?'mesures abîmées':nf(d.lidar_hz_meas,1)+' Hz au lieu de '+nf(d.lidar_hz,1));
  ligne('s_mot',d.hw_tmc_ok?'ok':'err',!d.hw_tmc_ok?(v?'pilote absent':'éteint'):!d.hw_motor_enabled?'au repos':d.hw_motor_ok?'référence prise':'sous tension');
  const a=penche(d);
  ligne('s_imu',!d.imu_ok?'warn':a<5?'ok':'warn',!d.imu_ok?'capteur absent':a<1?'de niveau':'penché de '+nf(a,1)+'°');
  const q=d.rssi;ligne('s_wifi',q>-75?'ok':'warn',(q>-60?'très bon':q>-75?'correct':'faible')+' ('+q+' dBm)');
}
function scan(d){
  const p=PHASES[d.state],pct=d.progress_pct,busy=d.scan_busy||d.ota_busy,sens=!busy&&(d.dir==='ask'||d.dir==='unknown'&&d.vin_v>=10.5);
  let t='Prêt à scanner',s='',note='';
  if(d.ota_busy){t='Mise à jour en cours';s='Ne coupez pas l’alimentation'}
  else if(p){t=p[0];s=(d.remaining_s>0?'Encore '+duree(d.remaining_s)+'. ':'')+p[1]}
  else if(d.state==='fault'){t='Scan impossible';s='';note=(d.error?d.error[0].toUpperCase()+d.error.slice(1):'Arrêt d’urgence ou défaut du moteur')+'.'}
  else if(d.dir==='ask')t='Sens du moteur à confirmer';
  else if(d.dir==='unknown'&&d.vin_v<10.5){t='Pas encore prêt';s='Branchez le bloc 12 V'}
  else if(d.dir==='unknown')t='Sens du moteur à vérifier';
  else if(!hostform.udp_host.value&&last)s='Indiquez d’abord la station de réception';
  else if(d.hw_lidar_crc_pct<0&&!d.hw_lidar_warn){t='Pas encore prêt';s='Le LiDAR n’envoie rien'}
  else if(d.vin_v<10.5){t='Pas encore prêt';s='Branchez le bloc 12 V'}
  else s='Posez le trépied et reculez';
  if(!p&&!note){if(d.imu_shock)note='Le trépied a bougé pendant le dernier scan : il vaut mieux le refaire.';
    else if(d.points_lost)note=d.points_lost.toLocaleString('fr-FR')+' points ont été perdus pendant le dernier scan.'}
  $('titre').textContent=t;$('sous').textContent=s;$('sous').hidden=!s;$('note').textContent=note;$('note').hidden=!note;
  $('pct').textContent=pct>=0?Math.floor(pct)+' %':'';$('barre').hidden=!(pct>=0);$('rempli').style.width=Math.max(0,pct)+'%';
  if(d.test&&d.test!=='running'&&d.test!==dit){const n=x=>x.toLocaleString('fr-FR');dit=d.test;
    if(d.test==='received')setMsg('essaimsg',d.test_received>=d.test_sent?`Test réussi : la station a reçu les ${n(d.test_sent)} points de la position ${d.test_pos}. `+(d.test_pos===1?'Envoyez aussi la position 2 pour essayer l’assemblage.':'Sur la station, cochez les deux essais puis assemblez-les.'):`Test incomplet : la station a reçu ${n(d.test_received)} points sur ${n(d.test_sent)}.`,d.test_received>=d.test_sent?'ok':'warn');
    else if(d.test==='no_reply')setMsg('essaimsg','La station n’a pas répondu. Vérifiez son adresse, qu’elle est allumée, et qu’elle est à jour.','err');
    else setMsg('essaimsg','Test arrêté.')}
  else if(d.test==='running'||p){dit='';setMsg('essaimsg','')}
  if(d.state==='testing'&&d.progress_pct>=100)$('sous').textContent='En attente de la réponse de la station';
  $('qualite').hidden=$('start').hidden=busy||d.dir!=='ok'||sens;$('sens').hidden=!sens;$('sens1').hidden=d.dir==='ask';$('sens2').hidden=d.dir!=='ask';$('rehome').disabled=busy||d.dir==='unknown';$('sensb').disabled=busy||d.vin_v<10.5;$('stop').hidden=!d.scan_busy;$('estop').classList.toggle('vif',d.scan_busy);
  $('start').textContent=d.state==='fault'?'Réessayer':'Lancer le scan';
  $('reboot').disabled=busy;
  $('essai').disabled=$('essai2').disabled=busy;
  [form,hostform].forEach(f=>f.querySelectorAll('button').forEach(b=>b.disabled=busy));
  $('flash').disabled=busy||!$('file').files[0];$('flashfs').disabled=busy||!$('filefs').files[0];
}
function details(d){
  const g=(a,b,c)=>[a,b,c].map(x=>nf(x,4)).join(' ; '),z=Math.abs(d.imu_gz),t='—';
  $('imu_g').textContent=d.imu_ok?g(d.imu_gx,d.imu_gy,d.imu_gz):t;
  $('imu_mag').textContent=d.imu_ok?nf(Math.hypot(d.imu_gx,d.imu_gy,d.imu_gz),4)+' g':t;
  $('imu_angles').textContent=d.imu_ok?nf(Math.atan2(d.imu_gx,Math.hypot(d.imu_gy,z))*57.2958,2)+'° / '+nf(Math.atan2(d.imu_gy,z)*57.2958,2)+'°':t;
  $('imu_ref').textContent=d.imu_ok&&d.imu_has_ref?g(d.imu_ref_gx,d.imu_ref_gy,d.imu_ref_gz):'au prochain scan';
  $('imu_tilt').textContent=d.imu_ok&&d.imu_has_ref?nf(d.imu_tilt_deg,2)+'°':t;
  const tot=d.frames_ok+d.frames_bad;
  $('psi').textContent=nf(d.psi_deg,2)+'°';
  $('crc').textContent=tot?nf(100*d.frames_ok/tot,1)+' % bonnes':'aucune';
  $('sg').textContent=d.sg_result<0?t:d.sg_result;
  $('queue').textContent=d.queue_depth;
  $('paq').textContent=d.packets_sent.toLocaleString('fr-FR')+(d.packets_resent?', dont '+d.packets_resent+' renvoyés':'');
  $('lost').textContent=d.points_lost;
  $('heap').textContent=Math.round(d.heap_free/1024)+' Ko';
  $('up').textContent=duree(d.uptime_s);
}
async function refresh(){
  try{
    const d=await api('/api/status');missed=0;last=d;
    $('ident').textContent=d.ip+' · version '+d.version;$('r_ver').textContent='version '+d.version;
    sante(d);scan(d);details(d);
  }catch(e){
    // Une réponse manquée arrive ; au-delà, l'affichage serait trompeur.
    if(++missed>=3){$('titre').textContent='Scanner injoignable';$('sous').textContent='Nouvel essai en cours…';$('pct').textContent='';$('barre').hidden=$('note').hidden=true;
      $('start').hidden=$('qualite').hidden=$('sens').hidden=true;document.querySelectorAll('#sante li').forEach(l=>{l.className='';l.lastChild.textContent='?'})}
  }
  setTimeout(refresh,1000);
}
async function cmd(c,fait){
  setMsg('cmdmsg','');
  try{await api('/api/command?cmd='+c,{method:'POST'});if(fait)setMsg('cmdmsg',fait)}
  catch(e){setMsg('cmdmsg',e.message,'err')}
}
$('start').onclick=()=>{if(last)scan({...last,scan_busy:true,state:'levelling',progress_pct:-1,remaining_s:0});cmd('start')};
$('stop').onclick=()=>cmd('stop','Arrêt demandé. Les points déjà pris sont gardés.');
$('estop').onclick=()=>cmd('estop','Moteur coupé.');
$('rehome').onclick=()=>{cmd('rehome');scrollTo({top:0,behavior:'smooth'})};
const essaiSens=()=>{cmd('dirtest');scrollTo({top:0,behavior:'smooth'})};
$('senst').onclick=$('sensr').onclick=$('sensb').onclick=essaiSens;
document.querySelectorAll('#sens2 [data-s]').forEach(b=>b.onclick=async()=>{const s=b.dataset.s;setMsg('cmdmsg','');
  try{await api('/api/direction?seen='+s,{method:'POST'});
    setMsg('cmdmsg',s==='cw'?'Le sens est bon, c’est enregistré. Essayez maintenant « Refaire la référence », dans Maintenance.':s==='ccw'?'Sens corrigé et enregistré, inutile de toucher aux fils. Essayez maintenant « Refaire la référence », dans Maintenance.':'Coupez le 12 V et vérifiez les quatre fils du moteur, puis refaites l’essai.',s==='none'?'warn':'ok')}
  catch(e){setMsg('cmdmsg',e.message,'err')}});
[['essai','test'],['essai2','test2']].forEach(([id,c])=>$(id).onclick=async()=>{
  setMsg('hostmsg','');setMsg('cmdmsg','');
  if(last&&hostform.udp_host.value.trim()!==$('r_host').textContent)return setMsg('hostmsg','Enregistrez d’abord la nouvelle adresse.','err');
  try{await api('/api/command?cmd='+c,{method:'POST'});scrollTo({top:0,behavior:'smooth'})}catch(e){setMsg('hostmsg',e.message,'err')}
});
$('reboot').onclick=async()=>{
  if(!confirm('Redémarrer le scanner ?'))return;
  try{await api('/api/reboot',{method:'POST'})}catch(e){if(!(e instanceof TypeError))return setMsg('cmdmsg',e.message,'err')}
  setMsg('cmdmsg','Redémarrage en cours, environ 10 s.');setTimeout(()=>setMsg('cmdmsg',''),12000);scrollTo({top:0,behavior:'smooth'});
};

function showSettings(s){
  form.lidar_hz.value=s.lidar_hz;form.speed.value=s.scan_speed_deg_s;form.end_deg.value=s.scan_end_deg;
  form.i_scan.value=s.current_scan_ma;form.i_home.value=s.current_homing_ma;
  const v=s.scan_speed_deg_s,f=s.scan_end_deg;let connu=false;
  presets.forEach(b=>{const la=Math.abs(b.dataset.v-v)<.01;connu=connu||la;b.setAttribute('aria-pressed',la);b.lastChild.textContent=duree(f/b.dataset.v)});
  $('qualite').firstChild.textContent='Qualité du scan'+(connu?'':' : vitesse personnalisée, '+duree(f/v));
  $('r_set').textContent=nf(v,1)+' °/s sur '+nf(f,0)+'°';
}
presets.forEach(b=>b.onclick=async()=>{setMsg('cmdmsg','');try{showSettings(await poster('/api/settings',{speed:b.dataset.v}))}catch(e){setMsg('cmdmsg',e.message,'err')}});
form.onsubmit=async ev=>{ev.preventDefault();try{showSettings(await poster('/api/settings',new FormData(form)));setMsg('setmsg','Réglages enregistrés.','ok')}catch(e){setMsg('setmsg',e.message,'err')}};
$('defaults').onclick=async()=>{if(!confirm('Revenir aux réglages d’usine ?'))return;try{showSettings(await api('/api/settings?defaults=1',{method:'POST'}));setMsg('setmsg','Valeurs d’usine rétablies.','ok')}catch(e){setMsg('setmsg',e.message,'err')}};
function showHost(h){hostform.udp_host.value=h.udp_host;$('hostport').textContent=h.udp_port;$('r_host').textContent=h.udp_host||'à indiquer'}
hostform.onsubmit=async ev=>{ev.preventDefault();try{const h=await poster('/api/host',{udp_host:hostform.udp_host.value.trim()});showHost(h);setMsg('hostmsg','Enregistré : les points partiront vers '+h.udp_host+'.','ok')}catch(e){setMsg('hostmsg',e.message,'err')}};

function installer(s,url){
  const drop=$('drop'+s),file=$('file'+s),btn=$('flash'+s),bar=$('bar'+s),msg='otamsg'+s;
  const pick=()=>{const f=file.files[0];if(!f)return;$('fname'+s).textContent=f.name+' ('+Math.round(f.size/1024)+' Ko)';btn.disabled=false;setMsg(msg,'')};
  ['dragover','dragleave','drop'].forEach(e=>drop.addEventListener(e,ev=>{ev.preventDefault();drop.classList.toggle('vise',e==='dragover');if(e==='drop'&&ev.dataTransfer.files.length){file.files=ev.dataTransfer.files;pick()}}));
  file.onchange=pick;
  btn.onclick=()=>{
    const f=file.files[0];if(!f)return;
    const fd=new FormData(),xhr=new XMLHttpRequest();fd.append('image',f,f.name);
    btn.disabled=true;bar.hidden=false;setMsg(msg,'Installation en cours, ne coupez pas l’alimentation.','warn');
    xhr.upload.onprogress=e=>{if(e.lengthComputable)$('fill'+s).style.width=(e.loaded/e.total*100).toFixed(1)+'%'};
    xhr.onload=()=>{const ok=xhr.status===200;setMsg(msg,ok?'Installé, le scanner redémarre. Rechargez la page dans 10 s.':'Échec : '+xhr.responseText,ok?'ok':'err');if(!ok)btn.disabled=false};
    xhr.onerror=()=>{setMsg(msg,'Connexion interrompue.','err');btn.disabled=false};
    xhr.open('POST',url);xhr.setRequestHeader('X-Lidar','1');xhr.send(fd);
  };
}
installer('','/update');installer('fs','/updatefs');
(async()=>{try{showSettings(await api('/api/settings'));showHost(await api('/api/host'))}catch(e){}refresh()})();
</script>
</body>
</html>)HTML";

bool busy() { return hooks.is_busy && hooks.is_busy(); }

// Pas de mot de passe. En revanche, tout ordre doit porter l'en-tête X-Lidar :
// un autre site ouvert dans le navigateur ne peut pas l'ajouter.
bool fromKnownPage() { return server.header("X-Lidar") == "1"; }

void refuse() { server.send(403, "application/json", "{\"error\":\"en-tête X-Lidar absent\"}"); }

void sendJson(int code, const String& body) {
    server.send(code, "application/json", body);
}

const char* dirStateName(DirState s);

void handleStatus() {

    const DeviceStatus d = statusSnapshot();
    const TestStatus t = statusTest();
    const ScanSettings& s = settings();

    const String error = scannerError();
    char body[2304];
    snprintf(body, sizeof(body),
             "{\"version\":\"%s\",\"ip\":\"%s\",\"state\":\"%s\","
             "\"psi_deg\":%.3f,\"lidar_hz_meas\":%.2f,\"lidar_hz\":%.2f,"
             "\"frames_ok\":%u,\"frames_bad\":%u,\"queue_depth\":%u,"
             "\"packets_resent\":%u,\"points_lost\":%u,\"progress_pct\":%.1f,"
             "\"remaining_s\":%.0f,\"error\":\"%s\","
             "\"packets_sent\":%u,\"sg_result\":%d,\"vin_v\":%.1f,"
             "\"rssi\":%d,\"heap_free\":%u,\"uptime_s\":%u,"
             "\"ota_busy\":%s,\"scan_busy\":%s,"
             "\"imu_ok\":%s,\"imu_shock\":%s,\"imu_has_ref\":%s,"
             "\"imu_gx\":%.4f,\"imu_gy\":%.4f,\"imu_gz\":%.4f,"
             "\"imu_ref_gx\":%.4f,\"imu_ref_gy\":%.4f,\"imu_ref_gz\":%.4f,"
             "\"imu_tilt_deg\":%.3f,"
             "\"hw_wifi_ok\":%s,\"hw_lidar_ok\":%s,\"hw_lidar_warn\":%s,"
             "\"hw_lidar_crc_pct\":%.1f,\"hw_tmc_ok\":%s,"
             "\"hw_tmc_version\":%u,\"hw_motor_enabled\":%s,"
             "\"hw_motor_ok\":%s,\"hw_motor_warn\":%s,"
             "\"dir\":\"%s\",\"test\":\"%s\",\"test_sent\":%u,\"test_received\":%u,\"test_pos\":%u}",
             FIRMWARE_VERSION, WiFi.localIP().toString().c_str(),
             scanStateName(d.state), d.psi_deg, d.lidar_hz_meas, s.lidar_hz,
             static_cast<unsigned>(d.frames_ok),
             static_cast<unsigned>(d.frames_bad),
             static_cast<unsigned>(d.queue_depth),
             static_cast<unsigned>(d.packets_resent),
             static_cast<unsigned>(d.points_lost), d.progress_pct, d.remaining_s,
             error.c_str(),
             static_cast<unsigned>(d.packets_sent), d.sg_result, scannerVinVolts(),
             static_cast<int>(d.rssi), static_cast<unsigned>(d.heap_free),
             static_cast<unsigned>(d.uptime_s), d.ota_busy ? "true" : "false",
             d.scan_busy ? "true" : "false", d.imu_ok ? "true" : "false",
             d.imu_shock ? "true" : "false", d.imu_has_ref ? "true" : "false",
             d.imu_gx, d.imu_gy, d.imu_gz, d.imu_ref_gx, d.imu_ref_gy,
             d.imu_ref_gz, d.imu_tilt_deg, d.wifi_ok ? "true" : "false",
             d.lidar_ok ? "true" : "false", d.lidar_warn ? "true" : "false",
             d.lidar_crc_pct, d.tmc_ok ? "true" : "false", d.tmc_version,
             d.motor_enabled ? "true" : "false",
             d.motor_ok ? "true" : "false", d.motor_warn ? "true" : "false",
             dirStateName(scannerDirState()), testResultName(t.result), static_cast<unsigned>(t.sent),
             static_cast<unsigned>(t.received), t.position);
    sendJson(200, body);
}

void handleInfo() {
    // Compatibilité avec l'ancienne route OTA.
    handleStatus();
}

void handleCommand() {
    if (!fromKnownPage()) return refuse();
    if (in_progress) return sendJson(503, "{\"error\":\"ota en cours\"}");

    String cmd = server.arg("cmd");
    cmd.toLowerCase();

    ScanCommand c;
    if (cmd == "start")
        c = ScanCommand::Start;
    else if (cmd == "stop")
        c = ScanCommand::Stop;
    else if (cmd == "rehome")
        c = ScanCommand::Rehome;
    else if (cmd == "estop")
        c = ScanCommand::EStop;
    else if (cmd == "test")
        c = ScanCommand::Test;
    else if (cmd == "test2")
        c = ScanCommand::Test2;
    else if (cmd == "dirtest")
        c = ScanCommand::DirTest;
    else
        return sendJson(400, "{\"error\":\"commande inconnue\"}");

    if ((c == ScanCommand::Start || c == ScanCommand::Rehome || c == ScanCommand::Test ||
         c == ScanCommand::Test2 ||
         c == ScanCommand::DirTest) &&
        busy())
        return sendJson(409, "{\"error\":\"scan ou test déjà en cours\"}");
    if ((c == ScanCommand::Start || c == ScanCommand::Rehome) && !scannerDirectionKnown())
        return sendJson(409, "{\"error\":\"sens du moteur à vérifier d'abord, sur la page du scanner\"}");

    // Coupure immédiate : la tâche moteur peut être occupée.
    if (c == ScanCommand::EStop) scannerEmergencyStop();

    if (!controlSend(c))
        return sendJson(503, "{\"error\":\"file de commandes pleine\"}");

    sendJson(200, "{\"ok\":true}");
}

void handleDirection() {
    if (!fromKnownPage()) return refuse();
    if (busy()) return sendJson(409, "{\"error\":\"mouvement en cours\"}");
    const String seen = server.arg("seen");
    DirAnswer a;
    if (seen == "cw")
        a = DirAnswer::Clockwise;
    else if (seen == "ccw")
        a = DirAnswer::CounterClockwise;
    else if (seen == "none")
        a = DirAnswer::NoMove;
    else
        return sendJson(400, "{\"error\":\"réponse inconnue\"}");
    if (!scannerAnswerDirection(a))
        return sendJson(409, "{\"error\":\"refaites d'abord l'essai du sens\"}");
    sendJson(200, "{\"ok\":true}");
}

const char* dirStateName(DirState s) {
    return s == DirState::Known ? "ok" : s == DirState::Ask ? "ask" : "unknown";
}

void handleReboot() {
    if (!fromKnownPage()) return refuse();
    if (in_progress) return sendJson(503, "{\"error\":\"ota en cours\"}");
    if (busy()) return sendJson(409, "{\"error\":\"balayage en cours\"}");

    sendJson(200, "{\"ok\":true}");
    Serial.println("[web] redémarrage demandé");
    scannerEmergencyStop();
    delay(300);
    ESP.restart();
}

String settingsJson() {
    const ScanSettings& s = settings();
    char body[320];
    snprintf(body, sizeof(body),
             "{\"lidar_hz\":%.2f,\"scan_speed_deg_s\":%.2f,\"scan_end_deg\":%.1f,"
             "\"current_scan_ma\":%u,\"current_homing_ma\":%u}",
             s.lidar_hz, s.scan_speed_deg_s, s.scan_end_deg,
             s.current_scan_ma, s.current_homing_ma);
    return String(body);
}

void handleSettingsGet() {
    sendJson(200, settingsJson());
}

void handleSettingsPost() {
    if (!fromKnownPage()) return refuse();
    if (busy())
        return sendJson(409, "{\"error\":\"modifier les reglage pendant un "
                             "balayage est refuse\"}");

    if (server.hasArg("defaults") && server.arg("defaults") == "1") {
        settings() = settingsDefaults();
    } else {
        ScanSettings& s = settings();
        if (server.hasArg("lidar_hz")) s.lidar_hz = server.arg("lidar_hz").toFloat();
        if (server.hasArg("speed")) s.scan_speed_deg_s = server.arg("speed").toFloat();
        if (server.hasArg("end_deg")) s.scan_end_deg = server.arg("end_deg").toFloat();
        if (server.hasArg("i_scan")) s.current_scan_ma = server.arg("i_scan").toInt();
        if (server.hasArg("i_home")) s.current_homing_ma = server.arg("i_home").toInt();
    }

    settingsClamp(settings());
    settingsSave();
    settingsApplyHardware();
    sendJson(200, settingsJson());
}

void sendHost() {
    const IPAddress h = hooks.host ? hooks.host() : IPAddress();
    const bool known = static_cast<uint32_t>(h) != 0;
    char body[64];
    snprintf(body, sizeof(body), "{\"udp_host\":\"%s\",\"udp_port\":%d}",
             known ? h.toString().c_str() : "", UDP_PORT);
    sendJson(200, body);
}

void handleHostGet() {
    sendHost();
}

void handleHostPost() {
    if (!fromKnownPage()) return refuse();
    if (in_progress) return sendJson(503, "{\"error\":\"ota en cours\"}");
    if (busy()) return sendJson(409, "{\"error\":\"balayage en cours\"}");

    String text = server.arg("udp_host");
    text.trim();
    IPAddress host;
    if (!networkParseHost(text, host) || host == WiFi.localIP())
        return sendJson(400, "{\"error\":\"adresse IPv4 invalide\"}");
    if (!hooks.set_host || !hooks.set_host(host))
        return sendJson(500, "{\"error\":\"enregistrement impossible\"}");
    sendHost();
}

void handleUpload() {
    HTTPUpload& up = server.upload();

    switch (up.status) {
        case UPLOAD_FILE_START: {
            upload_authorized = fromKnownPage();
            upload_refused = false;
            if (!upload_authorized) return;

            if (busy() && !OTA_ALLOW_DURING_SCAN) {
                upload_refused = true;
                Serial.println("[ota] refusé : balayage en cours");
                return;
            }

            Serial.printf("[ota] téléversement web %s « %s »\n",
                          upload_command == U_SPIFFS ? "filesystem" : "firmware",
                          up.filename.c_str());
            if (hooks.on_begin) hooks.on_begin();
            in_progress = true;

            if (upload_command == U_SPIFFS) LittleFS.end();

            if (!Update.begin(UPDATE_SIZE_UNKNOWN, upload_command)) {
                Update.printError(Serial);
                in_progress = false;
            }
            break;
        }
        case UPLOAD_FILE_WRITE:
            if (!in_progress) break;
            if (Update.write(up.buf, up.currentSize) != up.currentSize)
                Update.printError(Serial);
            break;
        case UPLOAD_FILE_END:
            if (!in_progress) break;
            if (Update.end(true))
                Serial.printf("[ota] %u octets écrits\n",
                              static_cast<unsigned>(up.totalSize));
            else
                Update.printError(Serial);
            in_progress = false;
            break;
        default:
            if (in_progress) {
                Update.abort();
                in_progress = false;
                if (hooks.on_abort) hooks.on_abort();
            }
            break;
    }
}

void handleUpdateResult() {
    if (!upload_authorized) return refuse();
    if (upload_refused) {
        server.send(503, "text/plain", "balayage en cours");
        return;
    }
    server.sendHeader("Connection", "close");
    if (Update.hasError()) {
        server.send(500, "text/plain", "echec de l'ecriture");
        if (hooks.on_abort) hooks.on_abort();
        return;
    }
    server.send(200, "text/plain", "ok");
    Serial.println("[ota] redémarrage");
    delay(400);
    ESP.restart();
}

void webTask(void*) {
    for (;;) {
        server.handleClient();
        if (OTA_ALLOW_DURING_SCAN || !busy()) ArduinoOTA.handle();
        vTaskDelay(pdMS_TO_TICKS(10));
    }
}

}  // namespace

bool otaInit(const String& hostname, const OtaHooks& h) {
    hooks = h;

    const esp_partition_t* running = esp_ota_get_running_partition();
    const esp_partition_t* next = esp_ota_get_next_update_partition(nullptr);
    Serial.printf("[web] partition active « %s »\n", running ? running->label : "?");

    if (next == nullptr) {
        Serial.println("[web] ERREUR : aucune seconde partition applicative");
        return false;
    }
    Serial.printf("[web] cible OTA « %s » (%u ko)\n", next->label,
                  static_cast<unsigned>(next->size / 1024));

    ArduinoOTA.setHostname(hostname.c_str());
    ArduinoOTA.setPort(OTA_PORT);

    ArduinoOTA.onStart([]() {
        const bool fs = ArduinoOTA.getCommand() == U_SPIFFS;
        Serial.printf("[ota] début espota (%s)\n", fs ? "filesystem" : "firmware");
        if (fs) LittleFS.end();
        if (hooks.on_begin) hooks.on_begin();
        in_progress = true;
    });
    ArduinoOTA.onProgress([](unsigned int done, unsigned int total) {
        static int last = -1;
        const int pct = total ? static_cast<int>(done * 100 / total) : 0;
        if (pct / 10 != last / 10) {
            Serial.printf("[ota] %d %%\n", pct);
            last = pct;
        }
    });
    ArduinoOTA.onEnd([]() {
        in_progress = false;
        Serial.println("[ota] terminé, redémarrage");
    });
    ArduinoOTA.onError([](ota_error_t error) {
        in_progress = false;
        Serial.printf("[ota] erreur %u\n", error);
        delay(400);
        ESP.restart();
    });
    ArduinoOTA.begin();

    MDNS.addService("http", "tcp", OTA_WEB_PORT);
    server.on("/", HTTP_GET, []() {
        server.send_P(200, "text/html", kIndexHtml);
    });
    server.on("/api/status", HTTP_GET, handleStatus);
    server.on("/api/command", HTTP_POST, handleCommand);
    server.on("/api/direction", HTTP_POST, handleDirection);
    server.on("/api/reboot", HTTP_POST, handleReboot);
    server.on("/api/settings", HTTP_GET, handleSettingsGet);
    server.on("/api/settings", HTTP_POST, handleSettingsPost);
    server.on("/api/host", HTTP_GET, handleHostGet);
    server.on("/api/host", HTTP_POST, handleHostPost);
    server.on("/info", HTTP_GET, handleInfo);
    server.on(
        "/update", HTTP_POST, handleUpdateResult, []() {
            upload_command = U_FLASH;
            handleUpload();
        });
    server.on(
        "/updatefs", HTTP_POST, handleUpdateResult, []() {
            upload_command = U_SPIFFS;
            handleUpload();
        });
    server.onNotFound([]() { server.send(404, "text/plain", "introuvable"); });
    static const char* kHeaders[] = {"X-Lidar"};
    server.collectHeaders(kHeaders, 1);
    server.begin();

    xTaskCreatePinnedToCore(webTask, "web", 8192, nullptr, 2, nullptr, 0);

    Serial.printf("[web] http://%s.local/ ou http://%s/\n", hostname.c_str(),
                  WiFi.localIP().toString().c_str());
    Serial.printf("[web] espota %s:%d\n", WiFi.localIP().toString().c_str(), OTA_PORT);
    return true;
}

bool otaInProgress() { return in_progress; }

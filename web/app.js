'use strict';
(() => {
const $ = id => document.getElementById(id);
const copy = {
  high:['Yüksek risk','High risk'], medium:['Orta risk','Medium risk'],
  play:['Oynat','Play'], pause:['Duraklat','Pause'], resume:['Devam','Resume'], replay:['Tekrar','Replay'],
  rewind:['Başa sar','Rewind'], speed:['Oynatma hızı','Playback speed'],
  download:['Tüm vaka raporunu indir','Download full case report'], report:['PDF raporu','PDF report'],
  home:['Merkez','Center'], chart:['Harita','Map'], settings:['Ayarlar','Settings'],
  critical:['Kritik risk','Critical risk'], low:['Düşük risk','Low risk'],
  prev:['Önceki ajan','Previous agent'], next:['Sonraki ajan','Next agent'],
  timeline:['Olay akışı','Timeline'], black:['Karadeniz','Black Sea'],
  sea:['Marmara Denizi','Sea of Marmara'], eu:['Avrupa','Europe'], asia:['Anadolu','Anatolia'],
  schematic:['Şematik harita','Schematic map'], layers:['Konum adları','Place names'],
  plus:['Yakınlaştır','Zoom in'], minus:['Uzaklaştır','Zoom out'], close:['Kapat','Close'],
  about:['Eğitim senaryosu çevrimdışı başlar. Seyir kararları kaptana aittir.','The training scenario starts offline. Navigation decisions remain with the captain.'],
  demo:['Çevrimdışı demo','Offline demo'], live:['Canlı modeller','Live models'],
  unavailable:['Yerel sunucu ve model yapılandırması gerekli.','Requires a local server and configured models.'],
  available:['Yalnızca seçili senaryo bir kez çalışır. Model kullanımı ücretli olabilir.','Runs the selected scenario once. Model usage may incur charges.'],
  agree:['Maskelenmiş senaryo verilerinin model sağlayıcılarına gönderilmesini onaylıyorum.','I consent to sending masked scenario data to model providers.'],
  run:['Bir kez çalıştır','Run once'], loading:['Kararlar hazırlanıyor…','Preparing decisions…'],
  error:['Canlı analiz tamamlanamadı. Önceki sonuçlar korunuyor.','Live analysis failed. Previous results are still shown.'],
  fallback:['Sunucuya ulaşılamadı. Yerleşik demo açık.','Server unavailable. Using the built-in demo.']
};
const roles = [['Güvenlik','Security'],['Veri analizi','Data analysis'],['Uyum','Compliance'],['Filo','Fleet'],['Müşteri','Customer']];
const scenarios = {
  "kritik": {
    "risk": "critical",
    "vessel": "MV Piri Reis I",
    "id": "PRV-2026-001",
    "point": [
      868,
      112
    ],
    "location": [
      "İstanbul Boğazı Kuzey Yaklaşımı",
      "Bosphorus, northern approach"
    ],
    "reason": [
      "Harita dosyasına müdahale girişimi ve konum sapması seyir sistemlerini etkileyebilir.",
      "An attempted chart modification and a position discrepancy may affect navigation systems."
    ],
    "events": [
      [
        "02:14:00",
        "ECDIS",
        "CRITICAL",
        "Yetkisiz USB bağlantısı ve haritaya müdahale girişimi.",
        "Unauthorized USB connection and attempted chart modification."
      ],
      [
        "02:16:30",
        "AIS_GPS",
        "HIGH",
        "Konumda 2,4 deniz mili sapma. GPS yanıltma şüphesi.",
        "Position shifted by 2.4 nautical miles. Possible GPS spoofing."
      ],
      [
        "02:18:10",
        "VSAT",
        "HIGH",
        "Bilinmeyen sunucuya şifreli çıkış trafiği.",
        "Encrypted outbound traffic to an unknown server."
      ]
    ],
    "decisions": [
      "ACIL_OT_IZOLASYONU",
      "CAPRAZ_OT_KORELASYON",
      "ORTAK_INCELEME",
      "KAPTANLA_PROGRAM_INCELEMESI",
      "ACIL_BRIFING"
    ]
  },
  "makine": {
    "risk": "high",
    "vessel": "MV Ufuk",
    "id": "PRV-2026-003",
    "point": [
      455,
      650
    ],
    "location": [
      "Marmara Denizi Batı Kesimi",
      "Western Sea of Marmara"
    ],
    "reason": [
      "Makine ekranları farklı devir değerleri gösteriyor. Ölçümlerin güvenilirliği belirsiz.",
      "Engine displays disagree on RPM. The reliability of the readings is uncertain."
    ],
    "events": [
      [
        "06:40:00",
        "OT_ENGINE",
        "MEDIUM",
        "Makine izleme ekranında veri akışı kesildi.",
        "Data feed to the engine monitor stopped."
      ],
      [
        "06:41:20",
        "OT_ENGINE",
        "HIGH",
        "Yedek ekran ile ana ekranın devir değerleri uyuşmuyor.",
        "Backup and primary displays show different RPM readings."
      ]
    ],
    "decisions": [
      "ACIL_OT_IZOLASYONU",
      "CAPRAZ_OT_KORELASYON",
      "IC_INCELEME_KAYDI",
      "KAPTANLA_PROGRAM_INCELEMESI",
      "ACIL_BRIFING"
    ]
  },
  "erisim": {
    "risk": "medium",
    "vessel": "MV Mercan",
    "id": "PRV-2026-004",
    "point": [
      902,
      696
    ],
    "location": [
      "Marmara Denizi Doğu Kesimi",
      "Eastern Sea of Marmara"
    ],
    "reason": [
      "Tekrarlanan oturum hatalarını arşiv erişimi izledi. Olay ofis ağıyla sınırlı.",
      "Repeated sign-in failures preceded an archive request. The incident is limited to the office network."
    ],
    "events": [
      [
        "15:05:00",
        "IT_OFFICE",
        "LOW",
        "Ofis ağında art arda başarısız oturum açma girişimleri kaydedildi.",
        "Repeated failed sign-ins on the office network."
      ],
      [
        "15:08:00",
        "IT_OFFICE",
        "MEDIUM",
        "Dosya arşivine olağan dışı erişim isteği reddedildi.",
        "An unusual request to access the file archive was denied."
      ]
    ],
    "decisions": [
      "STANDART_IT_KARANTINA",
      "OFIS_LOG_DOGRULAMA",
      "IC_INCELEME_KAYDI",
      "PLANLI_OFIS_BAKIMI",
      "KISA_BILGI"
    ]
  },
  "dusuk": {
    "risk": "low",
    "vessel": "MV Marmara Yıldızı",
    "id": "PRV-2026-002",
    "point": [
      1120,
      712
    ],
    "location": [
      "Tuzla Limanı Demir Sahası",
      "Tuzla Port anchorage"
    ],
    "reason": [
      "E-posta ağ geçidinde engellendi. Seyir sistemlerinde etki gözlenmedi.",
      "The gateway blocked the email. No impact on navigation systems was observed."
    ],
    "events": [
      [
        "09:30:00",
        "IT_OFFICE",
        "LOW",
        "Sahte liman faturası içeren oltalama e-postası engellendi.",
        "A phishing email with a fake port invoice was blocked."
      ]
    ],
    "decisions": [
      "STANDART_IT_KARANTINA",
      "OFIS_LOG_DOGRULAMA",
      "IC_INCELEME_KAYDI",
      "PLANLI_OFIS_BAKIMI",
      "KISA_BILGI"
    ]
  }
};
const decisions = {
  ACIL_OT_IZOLASYONU:['Acil ağ izolasyonu','Emergency network isolation','OT ve ofis ağları ayrılır. VSAT bağlantısı kısıtlanır.','Separate the OT and office networks and restrict the VSAT connection.'],
  CAPRAZ_OT_KORELASYON:['Sistem kayıtlarını karşılaştır','Compare system logs','ECDIS, AIS/GPS ve VSAT kayıtları zaman sırasına göre karşılaştırılır.','Compare ECDIS, AIS/GPS and VSAT logs in chronological order.'],
  ORTAK_INCELEME:['Ortak inceleme','Joint review','Filo ve hukuk ekipleri seyir güvenliğini ve kişisel veri riskini IMO rehberi ve KVKK kapsamında birlikte değerlendirir.','Fleet and legal teams jointly assess navigation and data risks under IMO guidance and the Turkish data protection law.'],
  KAPTANLA_PROGRAM_INCELEMESI:['Sefer programını gözden geçir','Review the voyage schedule','Filo ekibi sefer programını kaptanla değerlendirir.','The fleet team reviews the schedule with the captain.'],
  ACIL_BRIFING:['Acil bilgilendirme','Urgent briefing','Gemideki uyarıları inceliyoruz. Sizi arayacağız.','We are investigating the alerts on board and will call you.'],
  STANDART_IT_KARANTINA:['Ofis cihazını karantinaya al','Quarantine the office device','Ofis cihazı inceleme için ağdan ayrılır.','Disconnect the office device for inspection.'],
  OFIS_LOG_DOGRULAMA:['Ofis kayıtlarını incele','Check office logs','Ofis ağı kayıtları benzer girişimler için taranır.','Scan office network logs for similar attempts.'],
  IC_INCELEME_KAYDI:['İç inceleme kaydı','Internal review record','Ekip sonucu olay dosyasına ekler. Hukuk ekibi kişisel veri riskini KVKK kapsamında inceler.','Record the result in the incident file. Legal reviews data risks under Turkish data protection law.'],
  PLANLI_OFIS_BAKIMI:['Planlı ofis bakımı','Scheduled office maintenance','Ofis bakımı mevcut sefer takvimine göre planlanır.','Schedule office maintenance around the current voyage.'],
  KISA_BILGI:['Kısa bilgilendirme','Brief update','Ofis ağındaki uyarıyı inceliyoruz.','We are reviewing the office network alert.'],
  KISMI_AG_SEGMENTASYONU:['Kısmi ağ ayrımı','Partial network segmentation','Şüpheli bağlantılar kısıtlanır. OT trafiği izlenir.','Restrict suspicious connections and monitor OT traffic.'],
  GENISLETILMIS_IZLEME:['Yakın izleme','Enhanced monitoring','Ofis ağı ve e-posta kayıtları yakından izlenir.','Monitor the office network and email logs closely.'],
  TEKIL_LOG_ARSIVLEME:['Kayıtları koru','Preserve logs','Kayıtlar ayrı ayrı korunur ve incelenir.','Preserve and examine each log separately.'],
  PERIYODIK_OZET_KAYIT:['Haftalık takip','Weekly tracking','Girişim haftalık güvenlik raporuna eklenir.','Include the attempt in the weekly security report.'],
  PARALEL_INCELEME:['Paralel inceleme','Parallel reviews','Uyum uzmanı ekiplerin ayrı incelemelerini birleştirir.','Compliance combines the results of independent reviews.'],
  IKINCI_GOZ_KONTROLU:['İkinci kontrol','Second review','Kaydı ikinci bir uzman kontrol eder.','A second specialist checks the record.'],
  ALTERNATIF_TAKVIM:['Alternatif takvim','Alternative schedule','Filo ekibi olası gecikme için yeni takvim hazırlar.','Fleet prepares a revised schedule in case of delay.'],
  KALKIS_SAATI_INCELEMESI:['Kalkış saati kontrolü','Departure time review','Filo ekibi incelemenin kalkış saatine etkisini araştırır.','Fleet checks whether the review affects departure.'],
  ACIL_YAZILI_OZET:['Yazılı bilgilendirme','Written update','Gemideki uyarıları inceliyoruz. Size yazılı bilgi vereceğiz.','We are reviewing the alerts on board and will send a written update.'],
  RAPORLU_BILGI:['Raporla bilgilendirme','Incident report','Ofis ağındaki uyarıyı inceliyoruz. Sonucu raporumuza ekleyeceğiz.','We are reviewing the office network alert and will include the outcome in our report.']
};

const local = !document.querySelector('meta[name=standalone]') && location.protocol === 'http:' && ['localhost','127.0.0.1','[::1]'].includes(location.hostname);
const root = document.documentElement;
function savePreference(key, value) {
  try { localStorage.setItem(key, value); } catch { /* Session-only mode. */ }
}

let scenario = 'kritik', lang = 'tr', index = 0, zoom = 0, result = null;
try {
  if (localStorage.getItem('pk-theme') === 'light') root.dataset.theme = 'light';
  if (localStorage.getItem('pk-lang') === 'en') lang = 'en';
} catch { /* Storage is optional. */ }
let available = false, busy = false, request = 0, message = '', timer;
const translate = pair => pair[lang === 'tr' ? 0 : 1];
const t = key => translate(copy[key]);
const set = (id, value) => { $(id).textContent = value; };
const press = (id, value) => $(id).setAttribute('aria-pressed', String(value));
const compass = window.createCompass($('compass'), chooseAgent, pause);
let inspecting = null;
const duties = [
  ['Seyir ve ofis sistemlerinin birbirini nasıl etkileyebileceğini değerlendirir.', 'Assesses how navigation and office systems can affect each other.'],
  ['Kayıtları zaman sırasına koyar ve farklı sistemlerdeki bulguları karşılaştırır.', 'Orders the logs by time and compares evidence across systems.'],
  ['Olayın hangi şirket içi incelemeleri gerektirdiğini belirler.', 'Identifies which internal reviews are needed.'],
  ['Olayın sefer planına ve geminin operasyonlarına etkisini değerlendirir.', 'Assesses the impact on the voyage and vessel operations.'],
  ['Doğrulanan bilgileri müşteriye anlaşılır bir dille aktarır.', 'Communicates confirmed information to the customer.']
];

let opened = 0, soundOn = false;
const effects = makeShipAudio();
function audioLabel(){
  press('sound',soundOn);
  const title=soundOn?translate(['Sesi kapat','Mute']):translate(['Sesi aç','Enable sound']);
  $('sound').title=title;
  $('sound').setAttribute('aria-label',title);
}
$('sound').onclick=async()=>{
  if(soundOn){effects.mute();soundOn=false}
  else {soundOn=await effects.enable();if(soundOn)effects.cue('sonar')}
  audioLabel();
};
function select(i) {
  const agent = inspecting ?? i;
  compass.update(agent, lang, opened);
  set('role', translate(roles[agent]));
  set('count', (agent + 1) + ' / 5');
  set('compassHint',translate(['Bir dilime dokun veya ibreyi sürükle','Tap a sector or drag the needle']));
  if(agent>=opened){
    set('decision',translate(['Karar bekleniyor','Decision pending']));
    set('detail',translate(duties[agent])+' '+(playing ? '' : started ?
      translate(['Kararın açılması için oynatmaya devam et.','Resume to reveal the decision in sequence.']) :
      translate(['Kararları sırayla görmek için Oynat’a bas.','Press Play to reveal decisions in order.'])));
    return;
  }
  const entry = decisionAt(agent);
  set('decision', translate(entry));
  set('detail', translate(entry.slice(2)));
}

// Each event gets a turn before the five agent decisions.
let cursor = 0, playing = false, finished = false, tick, startedAt;
const turn = 3000;
let remaining = turn, rate = 1;
let frameID = 0, started = false;
const timeLeft = () => playing ? Math.max(0, remaining-(performance.now()-startedAt)*rate) : remaining;
function showProgress() {
  const total = events().length + roles.length;
  const fraction = finished ? 1 : 1 - timeLeft()/turn;
  const elapsed = finished ? total : cursor + fraction;
  $('elapsed').style.transform = 'scaleX(' + elapsed/total + ')';
  $('compass').style.setProperty('--sweep', (fraction*360)+'deg');
  const stamp = s => '0:' + String(Math.floor(s/1000)).padStart(2,'0');
  $('clock').textContent = stamp(elapsed*turn) + ' / ' + stamp(total*turn);
  if(started) drawVoyage(fraction);
  if (playing) frameID = requestAnimationFrame(showProgress);
}
const events = () => scenarios[scenario].events;
const eventSystem = code => ({
  IT_OFFICE:translate(['Ofis','Office']), OT_ENGINE:translate(['Makine','Engine']), AIS_GPS:'AIS/GPS'
})[code] || code;

function decisionAt(i) {
  const code = result?.reports[i].decision ?? scenarios[scenario].decisions[i];
  const entry = decisions[code];
  if (code === 'CAPRAZ_OT_KORELASYON' && scenario === 'makine')
    return [...entry.slice(0,2),'Ana ve yedek ekranın kayıtları zaman sırasına göre karşılaştırılır.',
      'Compare the primary and backup display logs in chronological order.'];
  if (code === 'IC_INCELEME_KAYDI' && scenario === 'makine')
    return [...entry.slice(0,2),'Filo ekibi riski IMO rehberine göre inceler ve sonucu kaydeder.',
      'Fleet reviews the risk using IMO guidance and records the outcome.'];
  return entry;
}

function drawMapEvents() {
  $('mapEvents').replaceChildren(...events().map(([time,system],i) => {
    const button = document.createElement('button');
    button.textContent = time.slice(0,5) + ' · ' + eventSystem(system);
    button.onclick = () => {started=true;jump(i)};
    return button;
  }));
}

let mapPoint=null, previousPaint='';
const reduced=matchMedia('(prefers-reduced-motion: reduce)');
function drawVoyage(fraction){
  const n=events().length, stage=Math.min(n-1,cursor);
  const [time,system,severity]=events()[stage];
  const step=cursor-n;
  const f=reduced.matches?0.65:Math.round(fraction*72)/72;
  const key=[scenario,cursor,lang,f,zoom,$('map').hidden,root.dataset.theme,mapPoint?.width,mapPoint?.height].join('/');
  if(previousPaint===key)return;
  previousPaint=key;
  const state={system,severity,step,f,stage,light:root.dataset.theme==='light',label:step<0?eventSystem(system):translate(roles[step])};
  if($('map').hidden){
    const distance=reduced.matches || step>=0 ? 0 : -9+18*(cursor+f)/n;
    $('voyage').style.setProperty('--travel',distance+'%');
    $('shipMotion').innerHTML=step<0?window.shipScene(state):window.fleetScene(step,f,state.light);
  }else if(mapPoint){
    $('mapMotion').innerHTML=window.chartScene(state,mapPoint);
  }
}
function updatePlayer() {
  const n = events().length;
  const selected = Math.min(cursor,n-1);
  const [time,system,severity,tr,en] = events()[selected];
  const label = finished ? 'replay' : playing ? 'pause' : cursor || remaining < turn ? 'resume' : 'play';
  set('play',t(label));
  $('play').setAttribute('aria-label',t(label));
  $('play').classList.toggle('playing',playing);
  set('step',(cursor+1) + ' / ' + (n + roles.length));
  if(finished)set('step',(n+roles.length)+' / '+(n+roles.length));
  $('step').title = cursor < n ? time + ' UTC' : translate(roles[index]);
  const risk = t(severity.toLowerCase());
  const agent = cursor >= n ? translate(roles[index]) + ' · ' + translate(decisionAt(index)) : '';
  set('eventDetail',agent || time + ' UTC · ' + risk + ' — ' + translate([tr,en]));
  const scanning = cursor < n;
  $('playback').hidden = !started;
  $('voyage').classList.toggle('fleet',started&&!scanning);
  $('shipMotion').hidden=!started;
  if(!started){$('voyage').style.removeProperty('--travel');$('shipMotion').replaceChildren();$('mapMotion').replaceChildren();previousPaint=''}
  $('textReport').disabled=$('download').disabled=busy || opened<roles.length;
  set('textReport',translate(['Metin raporunu indir (.txt)','Download text report (.txt)']));
  $('download').title=opened===roles.length?t('download'):translate(['Beş karar açılınca PDF hazır olacak','PDF unlocks after all five decisions']);
  $('download').setAttribute('aria-label',$('download').title);
  select(index);
  document.body.classList.toggle('scanning', started && scanning && inspecting===null);
  document.body.classList.toggle('in-play',playing);
  $('phase').textContent = finished ? translate(['Senaryo tamamlandı','Scenario complete']) :
    (scanning ? time + ' UTC · ' + eventSystem(system) : translate(['Karar','Decision'])+' '+(index+1)+' / 5 · '+translate(roles[index]));
  $('caption').textContent = scanning ? translate([tr,en]) : translate(decisionAt(index));
  cancelAnimationFrame(frameID);
  showProgress();
  Array.from($('mapEvents').children).forEach((button,i) =>
    button.setAttribute('aria-pressed',String(i === cursor)));
  Array.from($('events').children).forEach((row,i) => {
    row.classList.toggle('current',cursor === i);
    row.classList.toggle('pending',started && i > cursor);
  });
  $('marker').title = time + ' UTC · ' + eventSystem(system);
  positionMap();
}

function pause() {
  if (!playing) return;
  clearTimeout(tick);
  remaining = timeLeft();
  playing = false;
  updatePlayer();
}

function jump(step) {
  pause();
  inspecting = null;
  cursor = step;
  remaining = turn;
  finished = false;
  index = Math.max(0,step-events().length);
  // Revisiting a map alert rewinds the case, including both report gates.
  opened = Math.max(0,step-events().length+1);
  updatePlayer();
}

function advance() {
  inspecting = null;
  started = true;
  playing = true;
  startedAt = performance.now();
  if(remaining===turn) effects.cue(cursor<events().length && events()[cursor][2]==='CRITICAL'?'critical':'sonar');
  updatePlayer();
  tick = setTimeout(() => {
    playing = false;
    if (cursor + 1 === events().length + roles.length) {
      finished = true;
      effects.cue('done');
      updatePlayer();
      return;
    }
    jump(cursor + 1);
    advance();
  },remaining/rate);
}

function chooseAgent(i) {
  pause();
  inspecting = (i + roles.length) % roles.length;
  if (finished) {
    index=inspecting;
    cursor=events().length+index;
  }
  updatePlayer();
}

$('play').onclick = () => {
  if (playing) return pause();
  if (finished) {opened=0;jump(0)}
  advance();
};
$('rewind').onclick = () => {started = false; opened=0; jump(0);};
$('speed').onchange = () => {
  const resume = playing;
  pause();
  rate = Number($('speed').value);
  if (resume) advance();
};

function downloadReport(asText=false) {
  const data = scenarios[scenario];
  if(opened<roles.length||busy)return;
  const record={
    lang,id:data.id,vessel:data.vessel,location:translate(data.location),
    risk:t(data.risk),reason:translate(data.reason),mode:result?.mode==='live'?t('live'):t('demo'),
    events:events().map(([time,system,severity,tr,en])=>[time,eventSystem(system),t(severity.toLowerCase()),translate([tr,en])]),
    reports:roles.map((role,i)=>[translate(role),translate(decisionAt(i)),translate(decisionAt(i).slice(2))])
  };
  const file=asText?new Blob(['\uFEFF',[
    'PruvaKalkan · '+record.id+' · '+record.vessel,
    '2026-12-14 · '+record.location,record.mode+' · '+record.risk,record.reason,
    '',t('timeline')+' (UTC)',...record.events.map(row=>row.join(' · ')),
    '',...record.reports.map(([role,title,detail])=>role+' — '+title+'\r\n'+detail),
    '',t('about')
  ].join('\r\n')],{type:'text/plain;charset=utf-8'}):window.casePDF(record);
  const link = document.createElement('a');
  link.href = URL.createObjectURL(file);
  link.download = data.id + '-' + lang + (asText?'.txt':'.pdf');
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href),1000);
}
$('download').onclick=()=>downloadReport();
$('textReport').onclick=()=>downloadReport(true);

function drawEvents() {
  const rows = scenarios[scenario].events.map(([time,system,severity,tr,en], i) => {
    const event = result?.events[i];
    const row = document.createElement('li');
    row.dataset.severity = event?.severity || severity;
    const cells = [(event?.time || time).split('T').pop().slice(0,8), '',
      eventSystem(event?.system || system),
      translate([tr,en])];
    ['time','i','strong','span'].forEach((tag,j) => {
      const cell = document.createElement(tag);
      cell.textContent = cells[j];
      row.append(cell);
    });
    return row;
  });
  $('events').replaceChildren(...rows);
}

function positionChoices() {
  const menu = $('choices');
  if (!menu.matches(':popover-open')) return;
  const anchor = $('risk').getBoundingClientRect();
  const {clientWidth:w,clientHeight:h} = document.documentElement;
  const below = h - anchor.bottom - 20;
  const above = anchor.top - 20;
  const flip = below < menu.scrollHeight + 2 && above > below;
  menu.style.maxHeight = Math.min(h - 24, Math.max(0, flip ? above : below)) + 'px';
  const top = flip ? anchor.top - 8 - menu.offsetHeight : anchor.bottom + 8;
  menu.style.left = Math.max(12, Math.min(anchor.left, w - menu.offsetWidth - 12)) + 'px';
  menu.style.top = Math.max(12, Math.min(top, h - menu.offsetHeight - 12)) + 'px';
}
$('choices').addEventListener('beforetoggle', event => {
  if (event.newState === 'open') requestAnimationFrame(positionChoices);
});
window.addEventListener('resize', positionChoices);
window.addEventListener('scroll', positionChoices, {passive:true});

function positionMap() {
  if ($('map').hidden) return;
  const {clientWidth:w,clientHeight:h} = $('map');
  const [x,y] = scenarios[scenario].point;
  const scale = Math.max(w/1400,h/800) * Math.pow(1.45,zoom);
  const width = scale * 1400, height = scale * 800;
  const targetX = Math.max(w*.57, $('tag').offsetWidth + 46);
  const left = Math.min(0,Math.max(w-width,targetX-x*scale));
  const top = Math.min(0,Math.max(h-height,h*.5-y*scale));
  Object.assign($('world').style,{width:width+'px',height:height+'px',left:left+'px',top:top+'px'});
  Object.assign($('marker').style,{left:x*scale+'px',top:y*scale+'px'});
  mapPoint={x:left+x*scale,y:top+y*scale,width:w,height:h};
  $('mapMotion').setAttribute('viewBox','0 0 '+w+' '+h);
  if(started)drawVoyage(finished?1:1-timeLeft()/turn);
  $('minus').disabled = zoom === 0;
  $('plus').disabled = zoom === 4;
}

function showMap(open) {
  document.querySelector('main').classList.toggle('mapping',open);
  for (const id of ['voyage','timeline','agents']) $(id).hidden = open;
  $('mapInfo').hidden = $('map').hidden = !open;
  press('home',!open);
  press('chart',open);
  if (open) positionMap();
  else updatePlayer();
}

function settings() {
  set('availability',t(available ? 'available':'unavailable'));
  $('agree').disabled = !available || busy;
  $('run').disabled = !available || busy || !$('agree').checked;
  $('demo').disabled = $('play').disabled = busy;
  $('download').disabled=busy||opened<roles.length;
  for (const id of Object.keys(scenarios)) $(id).disabled = busy;
}

function labelTheme() {
  const coast = root.dataset.theme === 'dark' ? './coast-night.svg' : './coast.svg';
  if ($('coast').getAttribute('src') !== coast) $('coast').src = coast;
  const illustration = root.dataset.theme === 'dark' ? './ship-night.svg' : './ship.svg';
  if ($('ship').getAttribute('src') !== illustration) $('ship').src = illustration;
  const label = root.dataset.theme === 'dark'
    ? translate(['Açık temaya geç','Switch to light mode'])
    : translate(['Koyu temaya geç','Switch to dark mode']);
  $('theme').title = label;
  $('theme').setAttribute('aria-label',label);
}

function render() {
  labelTheme();
  audioLabel();
  document.documentElement.lang = lang;
  document.querySelectorAll('[data-t]').forEach(el => el.textContent = t(el.dataset.t));
  document.querySelectorAll('[data-label]').forEach(el => {
    el.title = t(el.dataset.label);
    el.setAttribute('aria-label',el.title);
  });
  const data = scenarios[scenario], low = scenario === 'dusuk';
  document.body.classList.toggle('low',low);
  document.body.dataset.risk = data.risk;
  for (const id of [...Object.keys(scenarios),'tr','en']) press(id,id === scenario || id === lang);
  set('level',t(data.risk));
  set('explanation',t(data.risk));
  set('reason',translate(data.reason));
  set('vessel',result?.vessel ?? data.vessel);
  set('tag',data.vessel);
  set('number',result?.id ?? data.id);
  set('place',translate(data.location));
  set('mode',result?.mode === 'live' ? t('live') : 'Demo');
  $('locate').title = t('chart');
  if (message) set('notice',t(message));
  drawEvents();
  drawMapEvents();
  updatePlayer();
  select(index);
  settings();
  positionMap();
}

function notice(key) {
  clearTimeout(timer);
  message = key;
  $('notice').hidden = !key;
  if (key) set('notice',t(key));
  if (key && key !== 'loading') timer = setTimeout(() => notice(''),5000);
}

async function run(live = false) {
  if (busy || (live && (!local || !available || !$('agree').checked))) return;
  const token = ++request;
  busy = live;
  started = false;
  opened=0;
  jump(0);
  $('agree').checked = false;
  if ($('options').open) $('options').close();
  if (!live) result = null;
  notice(live ? 'loading':'');
  render();
  if (!local) return;
  try {
    const response = await fetch('/api/run',{
      method:'POST', headers:{'Content-Type':'application/json'},
      body:JSON.stringify({scenario,live}), signal:AbortSignal.timeout(live ? 180000 : 5000)
    });
    if (!response.ok) throw Error();
    const data = await response.json();
    if (token !== request) return;
    if (data.mode !== (live ? 'live':'demo') || data.id !== scenarios[scenario].id ||
        !Array.isArray(data.reports) || data.reports.length !== 5 ||
        !data.reports.every(r => Object.hasOwn(decisions,r.decision)) ||
        !Array.isArray(data.events) || data.events.length !== scenarios[scenario].events.length ||
        !data.events.every(e => typeof e.time === 'string' && typeof e.system === 'string')) throw Error();
    result = data;
    notice('');
  } catch {
    if (token === request) notice(live ? 'error':'fallback');
  } finally {
    if (token === request) {
      busy = false;
      render();
    }
  }
}

for (const key of Object.keys(scenarios)) $(key).onclick = () => {
  $('choices').hidePopover();
  if (scenario === key) return;
  scenario = key;
  index = zoom = 0;
  run();
};
for (const key of ['tr','en']) $(key).onclick = () => { lang = key; savePreference('pk-lang',key); render(); };
$('theme').onclick = () => {
  root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
  savePreference('pk-theme',root.dataset.theme);
  labelTheme();
  audioLabel();
  updatePlayer();
};
$('prev').onclick = () => chooseAgent((inspecting ?? index)-1);
$('next').onclick = () => chooseAgent((inspecting ?? index)+1);
$('home').onclick = () => showMap(false);
$('chart').onclick = $('locate').onclick = () => showMap(true);
$('plus').onclick = () => { zoom++; positionMap(); };
$('minus').onclick = () => { zoom--; positionMap(); };
$('layers').onclick = () => {
  $('labels').hidden = !$('labels').hidden;
  press('layers',!$('labels').hidden);
};
new ResizeObserver(positionMap).observe($('map'));
$('settings').onclick = () => {
  $('agree').checked = false;
  settings();
  pause();
  $('options').showModal();
};
$('close').onclick = () => $('options').close();
$('agree').onchange = settings;
$('run').onclick = () => run(true);
$('demo').onclick = () => run();
run();
if (local) fetch('/api/status',{signal:AbortSignal.timeout(5000)})
  .then(response => response.ok ? response.json() : null)
  .then(data => { available = data?.liveAvailable === true; settings(); })
  .catch(() => { available = false; settings(); });
})();

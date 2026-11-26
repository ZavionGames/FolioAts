"use strict";
const $ = id => document.getElementById(id);
const el = (tag, text, cls) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
};
const tools = {match: {files: [], results: [], notice: ""}, read: {files: [], results: [], notice: ""}};
const keys = Object.create(null);
const fields = [
  ["teknik_beceri","Teknik beceri",30], ["deneyim","Deneyim",25],
  ["anahtar_kelime","Anahtar kelimeler",15], ["egitim_sertifika","Eğitim ve sertifikalar",10],
  ["basarilar","Başarılar ve etki",10], ["ats_format","ATS formatı",10]
];
let mode = "match", config, busy = false, plotLibrary;
const state = () => tools[mode];
const model = () => $("model").value === "custom" ? $("custom").value.trim() : $("model").value;
const activeKey = () => $("key").value.trim() || config?.configured.includes($("provider").value);

function notice(text) {
  state().notice = text;
  $("status").textContent = text;
}
function invalidate() {
  state().results = [];
  $("output").replaceChildren();
  notice("");
}
function sync() {
  const reading = mode === "read";
  $("count").textContent = state().files.length + " dosya";
  $("charCount").textContent = $("job").value.length.toLocaleString("tr-TR") + " karakter";
  $("modelInfo").textContent = [$("provider").value, model()].filter(Boolean).join(" · ");
  $("hint").textContent = !activeKey() ? "Başlamak için model ayarlarından API anahtarınızı girin." :
    "Analiz sırasında belge metni seçili sağlayıcıya gönderilir.";
  $("run").disabled = busy || !activeKey() || !model() || !state().files.length || (!reading && !$("job").value.trim());
  $("keyHint").textContent = config?.configured.includes($("provider").value) ?
    "Sunucuda anahtar tanımlı. Farklı bir anahtar kullanmak için alana girin." :
    "Anahtar yalnızca bu sayfa açıkken bellekte tutulur.";
}
function fileList() {
  $("fileList").replaceChildren();
  state().files.forEach((file, index) => {
    const row = el("li"), remove = el("button","✕");
    remove.setAttribute("aria-label",file.name + " dosyasını kaldır");
    remove.disabled = busy;
    remove.onclick = () => {state().files.splice(index,1); invalidate(); fileList();};
    row.append(el("span",file.name),remove); $("fileList").append(row);
  });
  sync();
}
function addFiles(list) {
  if (busy) return;
  const files = Array.from(list);
  if (!files.length) return;
  if (files.some(f => !/\.(pdf|docx|txt)$/i.test(f.name) || f.size > 20*1024*1024))
    return notice("PDF, DOCX veya TXT biçiminde, en fazla 20 MB boyutunda dosyalar seçin.");
  if (mode === "read" && files.length > 1) return notice("Okunabilirlik kontrolü için tek bir CV seçin.");
  state().files = mode === "read" ? files : state().files.concat(files);
  invalidate(); fileList();
}
function changeMode(next) {
  if (busy) return;
  mode = next;
  const reading = mode === "read";
  $("jobPanel").hidden = reading;
  document.querySelector(".layout").classList.toggle("reading",reading);
  $("matchTab").removeAttribute("aria-current"); $("readTab").removeAttribute("aria-current");
  $(mode + "Tab").setAttribute("aria-current","page");
  $("title").replaceChildren(document.createTextNode(reading ? "CV " : "İlan "),el("em",reading ? "okunabilirliği" : "eşleştirme"));
  $("subtitle").textContent = reading ? "Bir CV yükleyin. Yapay zekânın okuyabildiği bölümleri özgün alıntılarla inceleyin." :
    "İş ilanını ekleyin, aday dosyalarını yükleyin ve uyumu kanıtlarıyla karşılaştırın.";
  $("fileTitle").textContent = reading ? "CV dosyası" : "Aday dosyaları";
  $("files").multiple = !reading;
  $("run").textContent = reading ? "Okunabilirliği kontrol et →" : "Değerlendir →";
  $("status").textContent = state().notice;
  fileList(); render();
}
async function pack(file) {
  const data = await new Promise((resolve,reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result.split(",")[1]);
    reader.onerror = () => reject(new Error("Dosya okunamadı."));
    reader.readAsDataURL(file);
  });
  return {name:file.name,data};
}
async function post(path, data, binary=false) {
  const response = await fetch("/api/" + path,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});
  if (!response.ok) {
    const body = await response.json();
    const error = new Error(body.error || "İstek işlenemedi.");
    error.stop = body.stop;
    throw error;
  }
  return binary ? response.blob() : response.json();
}
function lock(value) {
  busy = value;
  for (const id of ["matchTab","readTab","settings","job","files","jobFile"]) $(id).disabled = busy;
  fileList();
}
async function run() {
  if ($("run").disabled) return;
  invalidate(); lock(true);
  const failures = [], files = state().files;
  $("progress").hidden=false; $("progress").max=files.length; $("progress").value=0;
  try {
    for (const [index,file] of files.entries()) {
      notice((index+1) + "/" + files.length + " · " + file.name + " inceleniyor…");
      try {
        const item = await post(mode,{provider:$("provider").value,model:model(),key:$("key").value.trim(),job:$("job").value,file:await pack(file)});
        state().results.push({name:file.name,item});
      } catch(error) {
        failures.push(file.name + " — " + error.message);
        if (error.stop) {
          if (index+1 < files.length) failures.push((files.length-index-1)+" dosya işlenmedi.");
          break;
        }
      }
      $("progress").value=index+1;
    }
    if (mode==="match") state().results.sort((a,b)=>b.item.genel_ats_puani-a.item.genel_ats_puani);
    render();
    notice(failures.join("\n") || "Değerlendirme tamamlandı.");
  } finally {
    $("progress").hidden=true; lock(false);
  }
}
function table(headers,rows) {
  const wrap=el("div",undefined,"tablewrap"), tbl=el("table"), head=tbl.createTHead().insertRow(), body=tbl.createTBody();
  headers.forEach(h=>head.append(el("th",h)));
  rows.forEach(row=>{const tr=body.insertRow();row.forEach(v=>tr.append(el("td",v)));});
  wrap.append(tbl);return wrap;
}
function section(parent,title,items) {
  parent.append(el("h3",title));
  if (!items.length) { parent.append(el("p","Bildirilmedi.")); return; }
  const ul=el("ul");items.forEach(x=>ul.append(el("li",x)));parent.append(ul);
}
function chart(node,item) {
  if (!plotLibrary) plotLibrary = new Promise((resolve,reject)=>{
    const js=el("script");js.src="/plotly.js";js.onload=resolve;js.onerror=reject;document.head.append(js);
  });
  plotLibrary.then(()=>{
    if (!node.isConnected) return;
    const labels=fields.map(f=>f[1]);
    Plotly.newPlot(node,[
      {type:"bar",orientation:"h",y:labels,x:fields.map(f=>f[2]),marker:{color:"#e8eddc"},hoverinfo:"skip"},
      {type:"bar",orientation:"h",y:labels,x:fields.map(f=>item.alt_puanlar[f[0]].puan),marker:{color:"#547e61"},hovertemplate:"%{y} · %{x} puan<extra></extra>"}
    ],{height:245,barmode:"overlay",showlegend:false,yaxis:{autorange:"reversed",automargin:true},margin:{l:40,r:15,t:8,b:26},paper_bgcolor:"transparent",plot_bgcolor:"transparent"},{displayModeBar:false,responsive:true});
  }).catch(()=>{node.textContent="Alt puanlar gerekçeler tablosunda yer alıyor.";});
}
function details(title,child) {
  const box=el("details");box.append(el("summary",title),child);return box;
}
function candidate({name,item}) {
  const a=el("article"), head=el("div",undefined,"resulthead"), score=item.genel_ats_puani, metric=el("span",score+"/100","score");
  metric.style.color=score>=80?"#15724d":score>=60?"#987600":score>=40?"#b45414":"#ab3741";
  head.append(el("h2",item.aday_adi),metric);a.append(head,el("small",name+" · "+item.oneri),el("p",item.ozet));
  const sum=fields.reduce((s,f)=>s+item.alt_puanlar[f[0]].puan,0);
  if (sum>score) a.append(el("p","Alt puan toplamı "+sum+". Zorunlu kriter tavanı "+score+" puan."));
  const graph=el("div",undefined,"chart");a.append(graph);
  chart(graph,item);
  a.append(details("Alt puanların gerekçeleri",table(["Alan","Puan","Gerekçe"],fields.map(([k,l,max])=>[l,item.alt_puanlar[k].puan+"/"+max,item.alt_puanlar[k].gerekce]))));
  for (const [label,items,cls] of [["Eşleşen anahtar kelimeler",item.eslesen_anahtar_kelimeler,"tags"],["Eksik anahtar kelimeler",item.eksik_anahtar_kelimeler,"tags missing"]]) {
    const tags=el("div",undefined,cls);items.forEach(w=>tags.append(el("span",w)));if(!items.length) tags.textContent="Bildirilmedi.";a.append(el("h3",label),tags);
  }
  a.append(el("h3","Zorunlu kriterler"),item.zorunlu_kriterler.length?table(["Kriter","Durum","Kanıt"],item.zorunlu_kriterler.map(k=>[k.kriter,k.durum,k.kanit])):el("p","Bildirilmedi."));
  for(const [l,k] of [["Güçlü yönler","guclu_yonler"],["Zayıf yönler","zayif_yonler"],["Format sorunları","format_sorunlari"],["CV iyileştirme önerileri","cv_iyilestirme_onerileri"]]) section(a,l,item[k]);
  return a;
}
function render() {
  const out=$("output"), results=state().results;out.replaceChildren();if(!results.length)return;
  if(mode==="read"){
    const {item,name}=results[0], a=el("article");
    a.append(el("h2","ATS okunabilirlik puanı"),el("div","%"+item.points,"score"),el("small",name),el("p","Puan, çıkarılan metni ve dört bölüm kanıtını ölçer. İşe kabul olasılığını göstermez."),
      table(["Kontrol","Puan","Kanıt"],item.rows.map(r=>[r.Kontrol,r.Puan,r.Kanıt])));
    if(item.tips.length)section(a,"İyileştirme önerileri",item.tips);
    a.append(details("Modele gönderilen metin",el("pre",item.text)));out.append(a);return;
  }
  const summary=el("article"), actions=el("div",undefined,"tools");
  for(const [ext,label] of [["csv","CSV indir"],["xlsx","Excel indir"]]){
    const b=el("button",label,"subtle");b.onclick=async()=>{
      try{const blob=await post(ext,{results},true),url=URL.createObjectURL(blob),a=el("a");a.href=url;a.download="ats-karsilastirma."+ext;a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);}
      catch(error){notice(error.message);}
    };actions.append(b);
  }
  summary.append(el("h2","Aday karşılaştırması"),actions,table(["Sıra","Aday","Dosya","ATS puanı","Öneri","Deneyim (yıl)",...fields.map(f=>f[1])],results.map(({item,name},i)=>[i+1,item.aday_adi,name,item.genel_ats_puani,item.oneri,item.toplam_deneyim_yili,...fields.map(f=>item.alt_puanlar[f[0]].puan)])));
  out.append(summary,...results.map(candidate));
}
function modelList() {
  const p=$("provider").value;
  const label = id => id === "baidu/ernie-5.5-flash-preview:free" ? "ERNIE-5.5-Flash-Preview (free)" : id;
  $("model").replaceChildren(...config.models[p].map(s=>new Option(label(s),s)),new Option("Başka model","custom"));
  $("key").value=keys[p] || ""; $("custom").value="";$("customRow").hidden=true;sync();
}
function clearReports() {
  for(const work of Object.values(tools)){work.results=[];work.notice="";}
  render();notice("");sync();
}
$("settings").onclick=()=>$("config").showModal();
$("done").onclick=()=>$("config").close();
$("provider").onchange=()=>{modelList();clearReports();};
$("model").onchange=()=>{$("customRow").hidden=$("model").value!=="custom";clearReports();};
$("custom").oninput=clearReports;
$("key").oninput=()=>{keys[$("provider").value]=$("key").value;sync();};
$("matchTab").onclick=()=>changeMode("match");$("readTab").onclick=()=>changeMode("read");
$("job").oninput=()=>{invalidate();sync();};
$("jobFile").onchange=async e=>{
  const file=e.target.files[0];if(!file)return;
  if(file.size>20*1024*1024){e.target.value="";return notice("İlan dosyası 20 MB sınırını aşıyor.");}
  lock(true);
  try{$("job").value=(await post("job",await pack(file))).text;invalidate();}
  catch(error){notice(error.message);}
  finally{e.target.value="";lock(false);}
};
$("files").onchange=e=>{addFiles(e.target.files);e.target.value="";};
for(const [label,input] of [["drop","files"],["txtLabel","jobFile"]]) $(label).onkeydown=e=>{
  if(e.key==="Enter"||e.key===" "){e.preventDefault();$(input).click();}
};
const drop=$("drop");
drop.ondragover=e=>{e.preventDefault();drop.classList.add("over");};
drop.ondragleave=()=>drop.classList.remove("over");
drop.ondrop=e=>{e.preventDefault();drop.classList.remove("over");addFiles(e.dataTransfer.files);};
$("run").onclick=run;
fetch("/api/config").then(r=>r.json()).then(c=>{
  config=c;$("provider").replaceChildren(...Object.keys(c.models).map(p=>new Option(p,p)));modelList();sync();
}).catch(()=>notice("Model ayarları yüklenemedi. Yerel sunucuyu kontrol edin."));

"use strict";
(() => {
  const source = pacingEvents;
  const get = id => document.getElementById(id);
  const color = {A:"#97c9ff", B:"#69e7d0", C:"#ffc786", D:"#ecaaff", X:"#97c9ff", Y:"#69e7d0"};
  const title = {A:".40", B:".41", C:".40 + skip", D:".41 + skip", X:".40 + both", Y:".41 + both"};
  const create = (parent, tag, attrs, val) => {
    const node = document.createElementNS("http://www.w3.org/2000/svg",tag);
    Object.entries(attrs).forEach(([attribute,value])=>node.setAttribute(attribute,value));
    if(val!==undefined)node.textContent=val;
    parent.appendChild(node);
    return node;
  };
  const text = (svg,x,y,value,anchor="start",cls="") => create(svg,"text",{x,y,"text-anchor":anchor,"class":cls},value);
  const rect = (svg,x,y,width,height,fill,extra={})=>create(svg,"rect",{x,y,width,height,fill,...extra});
  const line = (svg,x1,y1,x2,y2,stroke="#334957",extra={})=>create(svg,"line",{x1,y1,x2,y2,stroke,...extra});
  function legend(parent,items) {
    parent.replaceChildren();
    for(const [name,shade] of items){
      const elem=document.createElement("span"),swatch=document.createElement("i");
      swatch.style.background=shade;
      elem.append(swatch,document.createTextNode(name));
      parent.appendChild(elem);
    }
  }
  const runs = () => {
    const [series,letters]=get("contrast").value.split("-");
    const segment=get("phase").value;
    const options=source.filter(r=>r.g===series && r.s===segment && letters.includes(r.a));
    return [...letters].map(a=>options.filter(r=>r.a===a));
  };
  const mark = (read,unit)=>read.toFixed(2)+" "+unit;
  const pretty = {p:"Vulkan present starts",n:"NR GPU starts",f:"Framebuffer changes"};
  const times = (row,key)=>key==="f"?row.d.filter(v=>v<0).map(v=>-v-1):row[key];
  function gaps(entries,key) {
    const data=times(entries,key);
    return data.slice(1).map((v,i)=>(v-data[i])/1000);
  }
  function distribution(){
    const all=runs(),key=get("signal").value;
    const names=all.map(group=>group[0].a);
    const end=key==="f"?36:key==="n"?24:20;
    const size=key==="f"?2:1;
    const normalized=(raw)=>{
      const hist=new Array(1+end/size).fill(0);
      raw.forEach(v=>{hist[Math.min(hist.length-1,Math.floor(v/size))]+=100/raw.length;});
      return hist;
    };
    const profiles=all.map(group=>{
      const sets=group.map(e=>normalized(gaps(e,key)));
      return sets[0].map((_,i)=>sets.reduce((sum,t)=>sum+t[i],0)/sets.length);
    });
    const maximum=Math.max(10,10*Math.ceil(Math.max(...profiles.flat())/10));
    const svg=get("barchart");
    svg.replaceChildren();
    const x0=61,y0=205,w=958,h=178;
    const cols=profiles[0].length;
    const bw=w/cols;
    const format = v => v.toFixed(2)+"%";
    const info=get("feedback");
    svg.setAttribute("aria-label",pretty[key]+" gap distribution by launch, "+names.map(a=>title[a]).join(" versus "));
    for(let i=0;i<=4;i++){
      const y=y0-i*h/4;
      line(svg,x0,y,x0+w,y);
      text(svg,x0-9,y+4,(i*maximum/4)+"%","end");
    }
    const order=[0,1];
    legend(get("buildkey"),names.map((a,i)=>[title[a]+" · "+all[i].length+" runs",color[a]]));
    for(let i=0;i<cols;i++){
      const label=i===cols-1?end+"+ ms":(i*size)+" to <"+((i+1)*size)+" ms";
      const description=label+"   ·   "+names.map((a,j)=>title[a]+"  "+format(profiles[j][i])).join("    /    ");
      const x=x0+i*bw;
      const zone=create(svg,"g",{tabindex:0,role:"button","aria-label":description});
      rect(zone,x,y0-h,bw,h,"transparent",{"class":"hov"});
      for(const j of order){
        const len=profiles[j][i]*h/maximum;
        rect(zone,x+bw*(.11+.405*j),y0-len,bw*.365,len,color[names[j]],{rx:1.5});
      }
      const action=()=>{info.textContent=description;};
      for(const event of ["pointerenter","focus","click"])zone.addEventListener(event,action);
      zone.addEventListener("keydown",e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();action();}});
      text(svg,x+bw*.5,y0+20,i===cols-1?end+"+":i*size,"middle");
    }
    text(svg,x0+w/2,252,"Interval start (ms)","middle","major");
    const peak=profiles[0].indexOf(Math.max(...profiles[0]));
    info.textContent="Select a column to inspect both conditions. "+(peak===cols-1?end+"+":peak*size+" to <"+(peak+1)*size)+" ms accounts for "+profiles.map(p=>format(p[peak])).join(" and ")+".";
    const rows=get("distribution-rows");
    rows.replaceChildren();
    all.forEach((group,j)=>{
      const avg=k=>group.reduce((sum,r)=>sum+r.stats[key][k],0)/group.length;
      const tr=document.createElement("tr");
      [title[names[j]],mark(avg(0),"ms"),mark(avg(1),"ms"),mark(avg(2),"ms"),mark(avg(3),"ms"),avg(4).toFixed(2)+"%"].forEach((v,i)=>{
        const td=document.createElement(i?"td":"th");
        td.textContent=v;
        if(!i){td.className=names[j];td.scope="row";}
        tr.append(td);
      });
      rows.append(tr);
    });
  }
  function timeline(){
    const all=runs(), pair=+get("block").value;
    const left=all.map(group=>group.find(row=>row.b===pair));
    const windowMs=+get("range").value;
    const possible=Math.floor(Math.min(...left.map(sample=>sample.us))/1000)-windowMs;
    const seek=get("position");
    seek.max=possible;
    if(+seek.value>possible)seek.value=possible;
    const start=+seek.value,end=start+windowMs;
    get("positionLabel").textContent=(start/1000).toFixed(3)+"–"+(end/1000).toFixed(3)+" s";
    const svg=get("framechart");
    svg.replaceChildren();
    const x0=156,w=864;
    const xx=t=>x0+w*(t/1000-start)/windowMs;
    const names=["NR starts","Presents","FB changes"];
    const results=[];
    left.forEach((r,j)=>{
      const y0=29+147*j;
      const group=title[r.a];
      const counts=[];
      text(svg,7,y0,group,"start","major").style.fill=color[r.a];
      text(svg,x0,y0,r.key);
      const mask=v=>v>=start*1000 && v<end*1000;
      const bottom=y0+111;
      const blanks=r.d.map(v=>v<0?-v-1:v).filter(mask);
      for(let i=0;i<3;i++)rect(svg,x0,y0+8+i*35,w,31,"#12252e",{rx:3});
      for(const t of blanks)line(svg,xx(t),y0+9,xx(t),bottom,"#4c616b",{"stroke-dasharray":"3 3"});
      ["n","p","f"].forEach((key,i)=>{
        const y=y0+24+i*35;
        const points=times(r,key).filter(mask);
        counts.push(points.length);
        text(svg,7,y+4,names[i]);
        text(svg,x0-11,y+4,points.length,"end");
        for(const t of points){
          const x=xx(t);
          line(svg,x,y-10,x,y+10,color[r.a],{"stroke-width":2.1});
        }
      });
      results.push(group+"  "+counts[0]+" NR starts, "+counts[1]+" presents and "+counts[2]+" framebuffer changes");
    });
    for(let i=0;i<=6;i++){
      const x=x0+w*i/6;
      text(svg,x,311,Math.round(windowMs*i/6)+" ms",i===6?"end":i===0?"start":"middle");
    }
    svg.setAttribute("aria-label",results.join(". "));
    get("visible-counts").textContent=results.join(". ")+".";
  }
  const shortcuts = document.querySelectorAll("button[data-view]");
  for (const button of shortcuts) button.addEventListener("click", () => {
    get("contrast").value = button.dataset.view;
    get("phase").value = "pan";
    get("signal").value = "p";
    refresh();
  });
  function refresh(){
    for (const button of shortcuts) {
      button.setAttribute("aria-pressed", String(button.dataset.view === get("contrast").value &&
        get("phase").value === "pan" && get("signal").value === "p"));
    }
    const options=get("block");
    const selected=+options.value;
    const groups=runs();
    const ids=groups[0].map(e=>e.b).filter(b=>groups[1].some(e=>e.b===b));
    options.replaceChildren(...ids.map(b=>new Option("Block "+b,b)));
    if(ids.includes(selected))options.value=selected;
    distribution();
    timeline();
  }
  for(const name of ["phase","contrast"])get(name).addEventListener("change",refresh);
  get("signal").addEventListener("change",refresh);
  get("position").addEventListener("input",timeline);
  for(const name of ["range","block"])get(name).addEventListener("change",timeline);
  const filt=get("filter");
  const selectLogs=()=>{
    let count=0;
    for(const item of document.querySelectorAll("tr[data-version]")){
      item.hidden=filt.value!=="all"&&item.dataset.version!==filt.value;
      if(!item.hidden)count++;
    }
    get("shown").textContent=count+" launches";
  };
  filt.addEventListener("change",selectLogs);
  if (location.hash === "#pacing") get("contrast").value = "cross-BD";
  refresh();
  selectLogs();
})();

(() => {
  "use strict";
  const ids = key=>document.getElementById(key);
  const mode = ids("pairmode");
  if (!mode) return;
  const slider=ids("slice");
  const change=()=>{
    const option=mode.selectedOptions[0];
    for (const key of ["left","right"]) {
      const label = option.getAttribute("data-"+key+"-label");
      const pic=ids("image-"+key);
      pic.src=option.getAttribute("data-"+key);
      pic.alt=label+" · original game capture";
      ids("view-"+key).textContent=label;
      ids("open-"+key).textContent="Open "+label;
      ids("open-"+key).href=pic.getAttribute("src");
    }
    slide();
  };
  const slide=()=>{
    const v=Number(slider.value);
    ids("image-pair").style.setProperty("--divider",v+"%");
    ids("view-left").hidden=v<22;
    ids("view-right").hidden=v>78;
    ids("fraction").textContent=v+"% left image";
  };
  slider.addEventListener("input",slide);
  mode.addEventListener("change",change);
  change();
})();


(() => {
  const byId = id => document.getElementById(id);
  const samples = pacingGpu;
  const chart = byId("gpu-timing"), signal = byId("gpu-marker");
  const run = byId("gpu-run"), phase = byId("gpu-seg"), span = byId("gpu-span"), offset = byId("gpu-position");
  for (const row of samples.filter(rec => rec.s === "pan")) run.add(new Option(row.name,row.arm));
  const tracks = [
    ["tlas","TLAS builds","#84bded"],["ray","Ray tracing","#97c9ff"],["nr","Neural","#69e7d0"],
    ["flow","Optical flow","#ffc786"],["first","Interpolation 1","#ecaaff"],["second","Interpolation 2","#b7aff7"]
  ];
  function elem(parent, tag, attrs, value) {
    const n = document.createElementNS("http://www.w3.org/2000/svg",tag);
    for (const [key,v] of Object.entries(attrs)) n.setAttribute(key,v);
    if (value !== undefined) n.textContent = value;
    parent.appendChild(n);
    return n;
  }
  function paint() {
    const row = samples.find(item => item.arm === run.value && item.s === phase.value);
    const duration = Number(span.value);
    const limit = Math.floor(Math.min(...tracks.map(([key]) => row.lanes[key].spans.at(-1)[1]))/1e6);
    offset.max = Math.max(0,limit-duration);
    const start = Number(offset.value);
    const end = start+duration;
    const left = 218, right = 1009, scale = (right-left)/duration;
    const xx = t => left+(t-start)*scale;
    byId("gpu-time").textContent = start+"–"+end+" ms";
    const folder = "../data/pacing/diagnostics/"+row.id+"/";
    byId("gpu-csv").href = folder+"queues.csv";
    byId("gpu-nr").href = folder+"nr.csv";
    byId("gpu-sets").href = folder+"passes.csv";
    chart.replaceChildren();
    for(let k=0;k<=10;k++){
      const t=start+duration*k/10,x=xx(t);
      elem(chart,"line",{x1:x,x2:x,y1:8,y2:248,stroke:"#314555"});
      if (k%2===0) elem(chart,"text",{x,y:270,"text-anchor":"middle"},t+" ms");
    }
    elem(chart,"line",{x1:4,x2:right,y1:129,y2:129,stroke:"#537381","stroke-dasharray":"5 4"});
    let count=0;
    tracks.forEach(([key,label,color],idx)=>{
      const lane = row.lanes[key], y = 29+idx*39+(idx>=3?6:0);
      elem(chart,"text",{x:2,y:y+5,class:"major"},label);
      if(lane.q)elem(chart,"text",{x:left-12,y:y+5,"text-anchor":"end"},lane.q);
      elem(chart,"rect",{x:left,y:y-11,width:right-left,height:22,rx:2,fill:"#23333f",opacity:0.45});
      for(const [lo,hi] of lane.spans){
        if (hi<=start*1e6) continue;
        if (lo>=end*1e6) break;
        count++;
        const x1=xx(Math.max(start,lo/1e6)),x2=xx(Math.min(end,hi/1e6));
        const cue=label+" · "+(lane.q?lane.q+" · ":"")+(lo/1e6).toFixed(4)+"–"+(hi/1e6).toFixed(4)+" ms · "+((hi-lo)/1e6).toFixed(4)+" ms";
        const bar=elem(chart,"rect",{x:x1,y:y-10,width:Math.max(1,x2-x1),height:20,fill:color,rx:1.3,tabindex:0,role:"button","aria-label":cue});
        elem(bar,"title",{},cue);
        const show=()=>signal.textContent=cue;
        ["focus","click","pointerenter"].forEach(ev=>bar.addEventListener(ev,show));
        bar.addEventListener("keydown",ev=>{
          if(ev.key==="Enter"||ev.key===" "){ev.preventDefault();show();}
        });
      }
    });
    signal.textContent = row.name+" · "+row.title+" · "+count+" visible intervals";
  }
  [run,phase,span].forEach(el=>el.addEventListener("change",paint));
  offset.addEventListener("input",paint);
  paint();
})();

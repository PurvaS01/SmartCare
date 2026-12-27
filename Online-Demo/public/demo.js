// SmartCare online research prototype. All API calls are simulated in this browser.
(() => {
  "use strict";
  const KEY = "smartcare-online-demo-v1";
  const doctors = {
    dr_sharma: {name:"Dr. Sharma", specialty:"General Physician"},
    dr_patil: {name:"Dr. Patil", specialty:"Orthopedic"},
    dr_mehta: {name:"Dr. Mehta", specialty:"Pediatrician"},
    dr_deshmukh: {name:"Dr. Deshmukh", specialty:"Gynecologist"}
  };
  const fresh = () => ({
    beds:Object.fromEntries(Array.from({length:8},(_,i)=>["Bed "+(i+1),"Available"])),
    admissions:{},reservations:{},history:[],emergencies:[],nextAlert:1,
    patients:[],tokens:Object.fromEntries(Object.keys(doctors).map(k=>[k,1])),
    started:Date.now(),noise:[]
  });
  function read(){
    let s; try{s=JSON.parse(localStorage.getItem(KEY));}catch{}
    if(!s || !s.beds || !s.tokens){s=fresh();save(s);}
    return s;
  }
  const save = s => localStorage.setItem(KEY,JSON.stringify(s));
  const stamp = (ms=Date.now()) => new Date(ms).toLocaleString("en-IN",{hour12:false});
  const id = () => window.crypto?.randomUUID?.() || (Date.now().toString(36)+Math.random().toString(36).slice(2));
  const ok = (v,status=200) => new Response(JSON.stringify(v),{status,headers:{"Content-Type":"application/json"}});
  const err = (message,status=400) => ok({error:message,message},status);
  const record = (s,bed,action,patient=null) => {s.history.unshift({bed,action,patient,time:stamp()});s.history=s.history.slice(0,100);};
  const ageOK = a => Number.isInteger(Number(a)) && String(a).trim()!=="" && Number(a)>=0 && Number(a)<=120;
  const patientPosition = (s,p) => p.status==="Waiting"?s.patients.filter(q=>q.doctor_id===p.doctor_id&&q.status==="Waiting").findIndex(q=>q.id===p.id)+1:null;
  function noiseData(s, now=Date.now()){
    const recent=s.noise[0], active=!!recent && recent.until>now;
    const total=s.noise.reduce((n,e)=>n+(Math.max(0,Math.min(now,e.until)-e.start)/1000),0);
    const elapsed=Math.max(1,(now-s.started)/1000);
    return {level:active?64:3,status:active?"Noise Detected":"Silent",
      violations:s.noise.length,noisy_seconds:Math.round(total*10)/10,
      quiet_percent:Math.max(0,Math.round((1-total/elapsed)*1000)/10),
      current_seconds:active?(now-recent.start)/1000:0,
      history:s.noise.slice(0,100).map(e=>({start:stamp(e.start),end:e.until>now?null:stamp(e.until),duration:(Math.max(0,Math.min(now,e.until)-e.start))/1000,result:e.until>now?"Active":"Quiet restored"}))};
  }
  function handle(path,method,d,s,url) {
    const mutate = (v,status=200) => {save(s);return ok(v,status);};
    if(path==="/api/connection")return ok({arduino_connected:false,mode:"demo",port:"Simulated"});
    if(path==="/api/noise")return ok(noiseData(s));
    if(path==="/api/beds"){
      if(method==="GET")return ok(s.beds);
      if(!Object.hasOwn(s.beds,d.bed) || !["Available","Occupied","Cleaning","Reserved"].includes(d.status))return err("Invalid bed or status");
      if(d.status==="Reserved" || s.reservations[d.bed])return err("Use the reservation form or cancel the existing reservation first.",409);
      if(s.admissions[d.bed] && d.status!=="Occupied")return err("Transfer or discharge the admitted patient first.",409);
      if(s.beds[d.bed]!==d.status)record(s,d.bed,"Status: "+d.status);
      s.beds[d.bed]=d.status;
      return mutate({success:true,bed:d.bed,status:d.status,beds:s.beds,arduino_sent:null,message:"Simulated status updated"});
    }
    if(path==="/api/admissions"){
      if(method==="GET")return ok({admissions:s.admissions,reservations:s.reservations,history:s.history,beds:s.beds,doctors});
      const b=d.bed,a=d.action;
      if(!Object.hasOwn(s.beds,b))return err("Unknown bed");
      const demoName="Demo Patient "+b.split(" ")[1];
      if(a==="reserve"){
        if(s.beds[b]!=="Available"||s.reservations[b]||s.admissions[b])return err("Only available beds can be reserved.",409);
        const p={name:demoName,date:String(d.date||"").slice(0,10),remarks:"Demo reservation"};
        s.reservations[b]=p;s.beds[b]="Reserved";record(s,b,"Reserved",p);
      }else if(a==="cancel"){
        if(!s.reservations[b])return err("No reservation.",409);
        record(s,b,"Reservation cancelled",s.reservations[b]);delete s.reservations[b];s.beds[b]="Available";
      }else if(a==="admit"){
        if(s.admissions[b]||!["Available","Reserved"].includes(s.beds[b]))return err("Choose an available or reserved bed.",409);
        if(!ageOK(d.age)||!doctors[d.doctor])return err("Enter a valid age and doctor.");
        const p={id:"SC-"+id().slice(0,10).toUpperCase(),name:demoName,age:Number(d.age),doctor:doctors[d.doctor].name,admitted:stamp()};
        delete s.reservations[b];s.admissions[b]=p;s.beds[b]="Occupied";record(s,b,"Admitted",p);
      }else if(a==="discharge"){
        if(!s.admissions[b])return err("No admitted patient.",409);
        record(s,b,"Discharged",s.admissions[b]);delete s.admissions[b];s.beds[b]="Cleaning";
      }else if(a==="transfer"){
        const t=d.target;
        if(!s.admissions[b]||t===b||s.beds[t]!=="Available"||s.admissions[t])return err("Transfer requires an available destination bed.",409);
        const p=s.admissions[b];delete s.admissions[b];s.admissions[t]=p;s.beds[b]="Cleaning";s.beds[t]="Occupied";
        record(s,b,"Transferred to "+t,p);record(s,t,"Transferred from "+b,p);
      }else return err("Invalid action");
      return mutate({success:true,arduino_sent:null});
    }
    if(path==="/api/emergencies")return ok(s.emergencies);
    let m=path.match(/^\/api\/emergencies\/(\d+)\/(acknowledge|resolve)$/);
    if(m){
      const a=s.emergencies.find(x=>x.id===Number(m[1]));if(!a)return err("Alert not found",404);
      if(m[2]==="acknowledge"&&!a.acknowledged){a.acknowledged=true;a.acknowledged_ts=Date.now()/1000;a.acknowledged_at=stamp();}
      if(m[2]==="resolve"){
        if(!a.acknowledged)return err("Acknowledge the alert first",409);
        if(!a.resolved_ts){a.resolved_ts=Date.now()/1000;a.resolved_at=stamp();}
      }return mutate({success:true,alert:a});
    }
    if(path==="/api/opd/doctors")return ok(doctors);
    if(path==="/api/opd/register"&&method==="POST"){
      if(!ageOK(d.age)||!doctors[d.doctor_id])return err("Select a doctor and enter a valid demo age.");
      if(s.patients.length>=100)return err("Reset the demo to start a new session.",409);
      const token=s.tokens[d.doctor_id]++;
      const p={id:id(),token,name:"Demo Patient "+(s.patients.length+1),age:Number(d.age),mobile:"0000000000",doctor_id:d.doctor_id,doctor_name:doctors[d.doctor_id].name,specialty:doctors[d.doctor_id].specialty,status:"Waiting",rejoined:false,registered_at:stamp(),called_at:null,completed_at:null};
      s.patients.push(p);
      return mutate({success:true,patient:p,token,patient_id:p.id,waiting_position:patientPosition(s,p),tracking_url:"/patient_tracking.html?id="+encodeURIComponent(p.id)},201);
    }
    if(path==="/api/opd/queue"){
      const doc=url.searchParams.get("doctor_id");
      if(doc&&!doctors[doc])return err("Unknown doctor");
      return ok(Object.fromEntries((doc?[doc]:Object.keys(doctors)).map(k=>{
        const patients=s.patients.filter(p=>p.doctor_id===k);
        return [k,{doctor:doctors[k],patients,waiting:patients.filter(p=>p.status==="Waiting").length,called:patients.filter(p=>p.status==="Called").length,completed:patients.filter(p=>p.status==="Completed").length}];
      })));
    }
    if(path==="/api/opd/call-next"){
      if(!doctors[d.doctor_id])return err("Select a valid doctor");
      if(s.patients.some(p=>p.doctor_id===d.doctor_id&&p.status==="Called"))return err("Finish or update the currently called patient first",409);
      const p=s.patients.find(p=>p.doctor_id===d.doctor_id&&p.status==="Waiting");
      if(!p)return err("No waiting patients for this doctor",404);
      p.status="Called";p.called_at=stamp();return mutate({success:true,patient:p});
    }
    m=path.match(/^\/api\/opd\/patient\/([^/]+)$/);
    if(m){
      const p=s.patients.find(p=>p.id===decodeURIComponent(m[1]));if(!p)return err("Demo patient not found in this browser",404);
      return ok({patient_id:p.id,token:p.token,doctor_name:p.doctor_name,specialty:p.specialty,status:p.status,waiting_position:patientPosition(s,p),rejoined:p.rejoined,registered_at:p.registered_at,called_at:p.called_at,completed_at:p.completed_at});
    }
    m=path.match(/^\/api\/opd\/(complete|action)\/([^/]+)(?:\/([^/]+))?$/);
    if(m){
      const p=s.patients.find(p=>p.id===decodeURIComponent(m[2]));if(!p)return err("Demo patient not found",404);
      const a=m[1]==="complete"?"complete":m[3];
      const allowed={complete:["Called"],unattended:["Called"],reports:["Called"],ready:["Awaiting Reports"],"report-call":["Report Ready"],cancel:["Waiting","Called","Unattended","Awaiting Reports","Report Ready"],rejoin:["Unattended"]};
      if(!allowed[a]?.includes(p.status))return err("Action unavailable for current status",409);
      if(a==="rejoin"){
        if(p.rejoined)return err("Rejoin already used",409);
        const waiting=s.patients.filter(q=>q.doctor_id===p.doctor_id&&q.status==="Waiting");
        s.patients.splice(s.patients.indexOf(p),1);
        const anchor=waiting[Math.min(5,waiting.length)-1];s.patients.splice(anchor?s.patients.indexOf(anchor)+1:s.patients.length,0,p);
        p.status="Waiting";p.rejoined=true;
      }else if(a==="report-call"){
        if(s.patients.some(q=>q.doctor_id===p.doctor_id&&q.status==="Called"))return err("Finish current consultation first",409);
        p.status="Called";p.called_at=stamp();
      }else{
        p.status={complete:"Completed",unattended:"Unattended",reports:"Awaiting Reports",ready:"Report Ready",cancel:"Cancelled"}[a];
        if(a==="complete")p.completed_at=stamp();
      }
      return mutate({success:true,status:p.status,patient:p});
    }
    return err("Unknown demo API route",404);
  }
  const realFetch=window.fetch.bind(window);
  window.fetch=async(input,init={})=>{
    const u=new URL(typeof input==="string"?input:input.url||String(input),location.href);
    if(u.origin!==location.origin||!u.pathname.startsWith("/api/"))return realFetch(input,init);
    try{
      const method=(init.method||input.method||"GET").toUpperCase();
      const d=init.body?JSON.parse(init.body):{};
      return handle(u.pathname,method,d,read(),u);
    }catch(e){return err("Demo unavailable. Allow local browser storage and reload.",503);}
  };
  window.SmartCareDemo={
    noise(){
      const s=read(),now=Date.now(),recent=s.noise[0];
      if(recent&&recent.until>now)recent.until=now+8000;
      else s.noise.unshift({start:now,until:now+8000});
      save(s);
    },
    emergency(bed){
      const s=read();
      if(!["Bed 1","Bed 2"].includes(bed))return;
      if(s.emergencies.length>=100){alert("Reset the demo to create more alerts.");return;}
      s.emergencies.unshift({id:s.nextAlert++,bed,time:stamp(),message:"Simulated emergency button pressed",acknowledged:false,created_ts:Date.now()/1000,acknowledged_ts:null,resolved_ts:null,acknowledged_at:null,resolved_at:null});save(s);
    },
    reset(){save(fresh());},
    snapshot(){const s=read();return {bed:s.beds["Bed 1"],noise:noiseData(s)};}
  };
})();

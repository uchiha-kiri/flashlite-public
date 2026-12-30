/* PPAPI's real player property, verified against AS3 stage.quality on 34.0.0.376.
   HTML attributes and GetVariable('stage.quality') are not a live quality API.
   No movie reload, frame-rate change, drawing-mode change, or timer hooks. */
(function () {
  'use strict';
  if (window.__flashliteQuality) return;
  var names=['LOW','MEDIUM','HIGH'];
  var desired=Number(window.__flashliteQualityInitial)||1;
  if(desired<1||desired>3)desired=1;
  delete window.__flashliteQualityInitial;
  var movies=[],timer=0,pending=0,lastReport='',lastAt=0,repairs=0;
  var log=console.log.bind(console),now=Date.now.bind(Date);
  function read(movie) {
    try {
      if(typeof movie.TGetProperty!=='function')return '';
      return String(movie.TGetProperty('/',19)||'').toUpperCase();
    } catch(e) { return ''; }
  }
  function update() {
    var count=0,mask=0,failed=0;
    movies.forEach(function(movie){
      if(!document.documentElement.contains(movie))return;
      var actual=read(movie);
      if(!actual)return;
      count++;
      if(actual!==names[desired-1]) {
        try {
          if(typeof movie.TSetProperty==='function')movie.TSetProperty('/',19,names[desired-1]);
          else if(typeof movie.SetVariable==='function')movie.SetVariable('_quality',names[desired-1]);
        }catch(e) {}
        actual=read(movie);repairs++;
      }
      var i=names.indexOf(actual);
      if(i>=0)mask|=1<<i;
      if(actual!==names[desired-1])failed++;
    });
    var report=[desired,mask,count,failed].join(' '),time=now();
    if(count&&(report!==lastReport||time-lastAt>=2000)) {
      log('FLASHLITE_QUALITY '+report+' '+repairs);
      lastReport=report;lastAt=time;
    }
  }
  function scan() {
    pending=0;
    movies=Array.prototype.filter.call(document.querySelectorAll('object,embed'),function(movie){
      return /shockwave-flash/i.test(movie.getAttribute('type')||'')||
        /d27cdb6e-ae6d-11cf-96b8-444553540000/i.test(movie.getAttribute('classid')||'')||
        /\.swf(?:[?#]|$)/i.test(movie.getAttribute('src')||movie.getAttribute('data')||'');
    }).slice(0,32);
    if(movies.length&&!timer)timer=setInterval(update,500);
    if(!movies.length&&timer){clearInterval(timer);timer=0;}
    if(movies.length)update();
  }
  function schedule(){if(!pending)pending=setTimeout(scan,50);}
  window.__flashliteQuality={set:function(value){
    value=Number(value);if(value!==1&&value!==2&&value!==3)return false;
    desired=value;lastReport='';scan();return true;
  }};
  var observer=new MutationObserver(schedule);
  observer.observe(document,{childList:true,subtree:true});
  addEventListener('pagehide',function(){observer.disconnect();clearInterval(timer);clearTimeout(pending);timer=0;pending=0;});
  addEventListener('pageshow',function(event){if(event.persisted){observer.observe(document,{childList:true,subtree:true});scan();}});
  scan();
})();

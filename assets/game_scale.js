/* Injected only into the official Huoying main page and the isolated fixture.
   Keep native Flash rendering/input. Artwork never transforms the game. */
(function () {
  'use strict';
  if (window.__flashliteScale) return;
  var images=window.__flashliteBackdropData||[];
  delete window.__flashliteBackdropData;
  var pending=false,boundsStyle,observed,observer,backdrop,lastLayout='';
  var percent=0,clientWidth=0,clientHeight=0;
  var zoomId=0,hooks=false,lastDpr=0,rawAppend=Node.prototype.appendChild;
  function prepareMovie(node){
    if(!zoomId||!node||node.nodeType!==1)return;
    var movies=[];
    if(/^(object|embed)$/i.test(node.tagName))movies.push(node);
    if(node.querySelectorAll)movies=movies.concat(Array.prototype.slice.call(node.querySelectorAll('object,embed')));
    movies.forEach(function(movie){
      if(String(movie.getAttribute('type')).toLowerCase()!=='application/x-shockwave-flash'&&
         String(movie.getAttribute('classid')).toLowerCase()!=='clsid:d27cdb6e-ae6d-11cf-96b8-444553540000')return;
      // Only pass native zoom metadata. Keep the site's original drawing mode.
      var values={'browserzoom':'scale'}; // PPAPI obtains scale directly from Chromium's view.
      Object.keys(values).forEach(function(name){
        if(movie.tagName.toLowerCase()==='embed'){movie.setAttribute(name,values[name]);return;}
        var params=movie.getElementsByTagName('param'),param;
        for(var i=0;i<params.length;i++)if(String(params[i].name).toLowerCase()===name){param=params[i];break;}
        if(!param){param=document.createElement('param');param.name=name;rawAppend.call(movie,param);}
        param.value=values[name];
      });
    });
  }
  function installNativeZoom(){
    if(hooks||!zoomId)return;hooks=true;
    ['appendChild','insertBefore','replaceChild'].forEach(function(name){
      var original=Node.prototype[name];Node.prototype[name]=function(node){prepareMovie(node);return original.apply(this,arguments);};
    });
    var html=Object.getOwnPropertyDescriptor(Element.prototype,'innerHTML');
    function markup(value){
      if(typeof value!=='string'||!/<(?:object|embed)\b/i.test(value))return value;
      var holder=document.createElement('div');html.set.call(holder,value);prepareMovie(holder);return html.get.call(holder);
    }
    if(html&&html.get&&html.set&&html.configurable){
      Object.defineProperty(Element.prototype,'innerHTML',{configurable:true,enumerable:html.enumerable,get:html.get,set:function(value){html.set.call(this,markup(value));}});
      var adjacent=Element.prototype.insertAdjacentHTML;
      Element.prototype.insertAdjacentHTML=function(where,value){return adjacent.call(this,where,markup(value));};
    }
  }
  function schedule(){if(!pending){pending=true;requestAnimationFrame(apply);}}
  function artwork(target,d){
    if(!images.length)return;
    if(!backdrop){
      backdrop=document.createElement('div');backdrop.id='flashlite-backdrop';
      backdrop.setAttribute('aria-hidden','true');
      backdrop.style.cssText='position:fixed;left:0;top:0;right:0;bottom:0;overflow:hidden;pointer-events:none;z-index:-1;background:#111827';
      document.body.insertBefore(backdrop,document.body.firstChild);
    }
    var rect=target.getBoundingClientRect(),w=innerWidth,h=innerHeight;
    var key=[w,h,d,rect.left,rect.top,rect.right,rect.bottom].join('|');
    if(key===lastLayout)return;lastLayout=key;
    while(backdrop.firstChild)backdrop.removeChild(backdrop.firstChild);
    // Approved 400px sources retain detail; tiles stay 200 physical pixels wide.
    // Decode only where tiles meet visible margins; keep the native game intact.
    var stepX=(images[0].displayWidth+8)/d,stepY=(Math.max.apply(null,images.map(function(i){return i.displayHeight}))+8)/d,count=0;
    for(var col=0;col<Math.ceil(w/stepX)&&count<512;col++){
      var offset=col%2?stepY*.5:stepY*.15;
      for(var row=0;row<Math.ceil((h+offset)/stepY)&&count<512;row++){
        var asset=images[(col*7+row*11)%images.length],x=col*stepX,y=row*stepY-offset;
        var iw=asset.displayWidth/d,ih=asset.displayHeight/d;
        var left=Math.max(0,x),right=Math.min(w,x+iw),top=Math.max(0,y),bottom=Math.min(h,y+ih);
        if(right<=left||bottom<=top)continue;
        if(left>=rect.left&&right<=rect.right&&top>=rect.top&&bottom<=rect.bottom)continue;
        var image=document.createElement('img');image.src=asset.url;image.alt='';image.draggable=false;
        image.style.cssText='position:absolute;max-width:none;max-height:none;border:0;margin:0;padding:0;pointer-events:none;';
        image.style.left=x+'px';image.style.top=y+'px';image.style.width=iw+'px';image.style.height=ih+'px';
        backdrop.appendChild(image);count++;
      }
    }
  }
  function apply(){
    pending=false;var body=document.body,target=document.getElementById('resizeTarget');
    if(!body||!target)return;
    var d=window.devicePixelRatio||1;
    if(d!==lastDpr){lastDpr=d;console.info('FLASHLITE_NATIVE_ZOOM '+d);}
    if(!boundsStyle){boundsStyle=document.createElement('style');(document.head||document.documentElement).appendChild(boundsStyle);}
    if(typeof window.onResize==='function')window.onResize();
    // The official cashier deliberately collapses the target to 1px. Detect
    // its inline request before our manual-size CSS can conceal that state.
    var collapsed=parseFloat(target.style.width)<=2||parseFloat(target.style.height)<=2;
    // 1920x1080 bounds the UNZOOMED reference, never the final physical canvas.
    // Manual size comes from the native client, so a renderer resize/scrollbar
    // cannot divide it by the page zoom and silently undo the selected ratio.
    var manual=percent>0&&clientWidth>0&&clientHeight>0&&!collapsed;
    var dimensions=manual?'width:'+Math.max(1020,Math.min(1920,clientWidth))+'px!important;'+
      'height:'+Math.max(600,Math.min(1080,clientHeight))+'px!important;':'';
    var css='html{background:#111827!important}body{background:transparent!important}'+
      '#resizeTarget{max-width:1920px!important;max-height:1080px!important;'+dimensions+
      'position:relative;margin-left:auto!important;margin-right:auto!important}'+
      '#resizeTarget>object,#resizeTarget>embed,#resizeTarget>object>embed{display:block;width:100%!important;height:100%!important;max-width:100%!important;max-height:100%!important}';
    if(boundsStyle.textContent!==css)boundsStyle.textContent=css;
    // A 1px target is the official cashier overlay: leave it hidden.
    if(backdrop)backdrop.style.display=collapsed?'none':'';
    if(!collapsed&&target.offsetWidth>2&&target.offsetHeight>2){
      target.style.top=Math.max(0,(body.clientHeight-target.offsetHeight)/2)+'px';
      artwork(target,d);
    }
    if(observed!==target&&window.ResizeObserver){
      if(observer)observer.disconnect();observer=new ResizeObserver(schedule);observer.observe(target);observed=target;
    }
  }
  Object.defineProperty(window,'__flashliteScale',{value:function(value,w,h,id,nativeZoom){
    if(id>0&&id<=0x3fffffff){zoomId=id;if(nativeZoom!==false)installNativeZoom();}
    if(typeof value==='number'&&isFinite(value))percent=value;
    if(w>0&&h>0&&isFinite(w)&&isFinite(h)){clientWidth=w;clientHeight=h;}
    schedule();
  }});
  addEventListener('DOMContentLoaded',schedule,false);
  addEventListener('resize',schedule,false);
  addEventListener('scroll',schedule,{passive:true});
  var resolution;
  function watchResolution(){
    if(resolution)resolution.removeListener(watchResolution);
    resolution=matchMedia('(resolution: '+(window.devicePixelRatio||1)+'dppx)');
    resolution.addListener(watchResolution);schedule();
  }
  watchResolution();
})();

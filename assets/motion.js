// One seekable timeline for the entire edit. All times are measured from the approved audio.
function animateScenes(scenes) {
  const tl = gsap.timeline({paused:true});
  const root = document.querySelector('main');
  const width = root.clientWidth, height = root.clientHeight;
  const portrait = height > width;
  const full = {x:0,y:0,scale:1,opacity:1,clipPath:'inset(0% 0% 0% 0% round 0px)'};
  const insetX = Math.max(0, (width-height)/width*50);
  const insetY = Math.max(0, (height-width)/height*50);
  function presenter(s) {
    if (s.person === 'studio') {
      if (s.id === 'C2') return full;
      return {...full,x:portrait?0:(s.side==='right'?-1:1)*width*.22};
    }
    if (s.person !== 'corner') return {...full,opacity:0};
    const diameter = Math.min(width,height)*(portrait?.27:.34);
    const left = s.side === 'left';
    return {x:(left?-1:1)*(width*.45-diameter/2),y:height*(portrait?.25:.18),
      opacity:1,scale:diameter/Math.min(width,height),
      clipPath:`inset(${insetY}% ${insetX}% ${insetY}% ${insetX}% round ${Math.max(width,height)}px)`};
  }
  scenes.forEach((s,idx)=>{
    const node = document.querySelector('#scene-'+s.index);
    const q = sel=>node.querySelector(sel);
    const all = sel=>Array.from(node.querySelectorAll(sel));
    const {start,duration:d}=s;
    if(node.classList.contains('media-scene')) {
      tl.set(node,{visibility:'visible'},start);
      tl.set(node,{visibility:'hidden'},start+d);
    }
    const absolute = f=>start+f*d;
    const easeTime=Math.min(.35,d*.14);
    const next=scenes[idx+1];
    tl.to('#footage',{...presenter(s),duration:easeTime,ease:'power2.inOut'},start);
    if (!next || next.start>start+d+.001)
      tl.to('#footage',{...full,duration:easeTime,ease:'power2.inOut'},start+d-easeTime);
    // Reserve the opening and closing frames for complete entrance/exit actions.
    const beats=all('[data-cue]');
    const maxBeat=Math.max(1,...beats.map(n=>+n.dataset.cue));
    for(const n of beats) {
      const i=+n.dataset.cue;
      const when=start+(s.beats[i]??(d*(.06+.6*i/maxBeat)));
      if (n.dataset.motion==='write') {
        tl.fromTo(n,{clipPath:'inset(0% 100% 0% 0%)'},{clipPath:'inset(0% 0% 0% 0%)',duration:Math.min(d*.20,start+d-when),ease:'none'},when);
      }
      const from=({rise:{y:20},stamp:{scale:1.55,rotation:-8},write:{x:-15},pulse:{scale:.86}})[n.dataset.motion];
      tl.fromTo(n,{...from,opacity:0,transformOrigin:'50% 50%'},
        {x:0,y:0,rotation:0,scale:1,opacity:1,duration:Math.min(easeTime,start+d-when),ease:'power3.out'},when);
    }
    const board=q('.board');
    if(board) {
      tl.fromTo(board,{opacity:0,rotationY:-9,y:9},{opacity:1,rotationY:0,y:0,duration:easeTime},start);
      tl.to(board,{opacity:0,duration:easeTime},start+d-easeTime);
    }
    for(const n of all('[data-count]')) {
      const value=+n.dataset.count;
      tl.fromTo(n,{textContent:0},{textContent:value,snap:{textContent:Number.isInteger(value)?1:.01},duration:d*.56},absolute(.16));
    }
    for(const n of all('[data-arc]')) tl.to(n,{attr:{'stroke-dashoffset':n.dataset.arc},duration:d*.58},absolute(.14));
    all('[data-dot]').forEach(n=>tl.fromTo(n,{opacity:.15},{opacity:1,duration:d*.06},absolute(.12+.56*n.dataset.dot/100)));
    for(const n of all('[data-travel]')) tl.fromTo(n,{x:0},{x:+n.dataset.travel,duration:d*.66,ease:'none'},absolute(.12));
    for(const n of all('[data-fill],[data-grow]')) {
      const prop=n.hasAttribute('data-fill')?'scaleY':'scaleX';
      tl.fromTo(n,{[prop]:0,transformOrigin:'left bottom'},{[prop]:1,duration:d*.48},absolute(.18));
    }
    const camera=q('[data-camera]');
    if(camera) {
      const n=+camera.dataset.nodes;
      const overview=Math.min(1,870/(270*n));
      const first=s.id==='C1a'?overview:1.48;
      tl.fromTo(camera,{scale:first,x:0,svgOrigin:'120 265'},
        {scale:1.38,x:125,duration:d*.22},absolute(.05));
      for(let j=1;j<n;j++) tl.to(camera,{x:125-270*j*1.38,duration:d*.45/n},absolute(.28+.48*(j-1)/(n-1)));
      if(s.id==='C1a') tl.to(camera,{x:0,scale:overview,duration:d*.16},absolute(.78));
    }
    const flip=q('.flip-object');
    if(flip) {
      tl.fromTo(flip,{rotationY:-58,y:16,opacity:0},{rotationY:0,y:0,opacity:1,duration:d*.17,ease:'power3.out'},start);
      tl.to(flip,{rotationZ:2,y:-4,duration:d*.21},absolute(.19));
      tl.to(flip,{rotationY:180,rotationZ:-1,y:1,duration:d*.29,ease:'power2.inOut'},absolute(.46));
    }
    for(const n of all('[data-draw]'))
      tl.fromTo(n,{attr:{'stroke-dashoffset':1}},{attr:{'stroke-dashoffset':0},duration:d*.15},start+(s.beats[+n.parentNode.dataset.cue]??d*(.06+.6*(+n.parentNode.dataset.cue)/maxBeat)));
    const tiles=all('[data-item]');
    if(s.pattern==='focus' && tiles.length) {
      const target=tiles[s.focus], bounds=target.getBBox();
      tiles.filter(n=>n!==target).forEach(n=>tl.to(n,{opacity:0,duration:d*.16},absolute(.42)));
      tl.to(target,{x:500-bounds.x-bounds.width/2,y:270-bounds.y-bounds.height/2,
        scale:1.18,transformOrigin:'center',duration:d*.24},absolute(.48));
    } else if(s.pattern==='cycle' && tiles.length) {
      tiles.forEach((n,i)=>{
        const when=absolute(.12+.64*i/tiles.length);
        tl.fromTo(n,{opacity:.4},{opacity:1,duration:d*.08},when);
        tl.to(n,{opacity:.45,duration:d*.06},when+d*.64/tiles.length);
      });
    }
    if(q('[data-wall]')) tl.fromTo(q('[data-wall]'),{scale:1.21,transformOrigin:'center'},{scale:1,duration:d*.8},absolute(.1));
    if(q('[data-chapter]')) tl.to(q('[data-chapter]'),{scale:.48,transformOrigin:'right top',y:-65,duration:d*.2},absolute(.64));
    if(q('[data-badge]')) tl.to(q('[data-badge]'),{scale:.38,x:220,y:-105,transformOrigin:'center',duration:d*.22},absolute(.54));
    if(q('[data-message]')) {
      for(const row of all('[data-selected]')) {
        const selected=row.dataset.selected==='yes';
        tl.to(row,{opacity:selected?1:.2,scale:selected?1.05:.96,transformOrigin:'center',duration:d*.14},absolute(.72));
      }
    }
    if(q('[data-trim]')) {
      const [left,middle,right]=q('[data-trim]').children;
      tl.to(middle,{opacity:0,scaleX:0,transformOrigin:'center',duration:d*.17},absolute(.49));
      tl.to(left,{x:151,duration:d*.18},absolute(.60));
      tl.to(right,{x:-151,duration:d*.18},absolute(.60));
      tl.to(q('[data-trim]').nextElementSibling,{opacity:0,duration:d*.12},absolute(.63));
    }
    if(q('.screen-inner')) {
      const [x,y,w,h]=s.region;
      const target=q('.target');
      tl.fromTo(target,{opacity:0},{opacity:1,duration:easeTime},absolute(.32));
      const zoom=Math.min(1.8,.96/Math.max(w,h));
      const shift=center=>Math.min(0,Math.max(100*(1-zoom),50-100*center*zoom));
      tl.to(q('.screen-inner'),{scale:zoom,xPercent:shift(x+w/2),yPercent:shift(y+h/2),
        transformOrigin:'0 0',duration:d*.32},absolute(.27));
      tl.to(q('.screen-inner'),{scale:1,xPercent:0,yPercent:0,duration:d*.18},absolute(.78));
    }
    const title=q('div.headline');
    if(title) {
      title.style.fontSize=Math.min(width*.15,width*.85/Math.max(1,[...title.textContent].length))+'px';
      tl.fromTo(title,{opacity:0,y:24},{opacity:1,y:0,duration:easeTime},start);
    }
    const matte=q('.matte');
    if(matte) tl.fromTo(matte,{opacity:0,y:15},{opacity:1,y:0,duration:easeTime},start);
  });
  return tl;
}

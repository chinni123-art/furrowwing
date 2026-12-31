/* Offline CAD viewer. Rasterize the actual OpenSCAD triangles with a depth buffer.
   No GPU, model hosting, CDN or network access is required. */
async function mountViewer(canvas, encoded) {
  const bytes = Uint8Array.from(atob(encoded), x=>x.charCodeAt(0));
  const data = await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  const view = new DataView(data), parts = [];
  let offset = 0;
  for (let i=0;i<5;i++){
    const n=view.getUint32(offset,true);
    parts.push(new Int16Array(data,offset+4,n*10));
    offset+=4+n*20;
  }
  const ctx=canvas.getContext('2d',{alpha:true});
  const colors=[[244,242,232],[32,40,45],[70,78,83],[255,99,22],[181,191,192],[18,46,69],[48,140,192],[139,245,206]];
  let yaw=.54, tilt=.31, zoom=1, gap=0, pod=1, pending=false;
  // In camera coordinates, positive depth points out of the screen.
  function draw(){
    pending=false;
    if (!canvas.clientWidth || !canvas.clientHeight) return;
    const dpr=Math.min(2,devicePixelRatio,1420/canvas.clientWidth);
    const w=Math.round(canvas.clientWidth*dpr), h=Math.round(canvas.clientHeight*dpr);
    if (canvas.width!==w || canvas.height!==h) { canvas.width=w; canvas.height=h; }
    const scene=ctx.createImageData(w,h), pixels=scene.data;
    const depth=new Float32Array(w*h).fill(-Infinity);
    const scale=Math.min(w/880,h/(570+Math.abs(Math.sin(tilt))*315))*zoom;
    const c=Math.cos(yaw), s=Math.sin(yaw), t=Math.cos(tilt), u=Math.sin(tilt);
    const x=new Float64Array(3),y=new Float64Array(3),z=new Float64Array(3);
    for(const part of [0,pod]){
      const f=parts[part];
      for(let k=0;k<f.length;k+=10){
        for(let a=0;a<3;a++){
          const j=k+3*a;
          const X=f[j]/50, Y=f[j+1]/50, Z=f[j+2]/50+17+(gap*.35)-(part?gap:0);
          const d=s*X-c*Y;
          x[a]=w*.5+scale*(c*X+s*Y);
          y[a]=h*.5+scale*(d*u-Z*t);
          z[a]=scale*(d*t+Z*u);
        }
        const ax=x[1]-x[0], ay=y[1]-y[0], az=z[1]-z[0];
        const bx=x[2]-x[0], by=y[2]-y[0], bz=z[2]-z[0];
        const det=ax*by-ay*bx;
        if(Math.abs(det)<.00001) continue;
        const x0=Math.max(0,Math.ceil(Math.min(...x))), x1=Math.min(w-1,Math.floor(Math.max(...x)));
        const y0=Math.max(0,Math.ceil(Math.min(...y))), y1=Math.min(h-1,Math.floor(Math.max(...y)));
        if (x0>x1||y0>y1) continue;
        const nx=(ay*bz-az*by)/det, ny=(az*bx-ax*bz)/det;
        const lum=.61+.56*Math.max(0,(.61-.4*nx-.68*ny)/Math.sqrt(nx*nx+ny*ny+1));
        const color=colors[f[k+9]], red=lum*color[0], green=lum*color[1], blue=lum*color[2];
        for(let row=y0;row<=y1;row++){
          const v=row-y[0];
          for(let col=x0;col<=x1;col++){
            const q=col-x[0];
            const a=(q*by-v*bx)/det, b=(v*ax-q*ay)/det;
            if(a<-.00001||b<-.00001||a+b>1.00001) continue;
            const d=z[0]+a*az+b*bz, i=row*w+col;
            if(depth[i]>=d) continue;
            depth[i]=d;
            const p=i*4;
            pixels[p]=red; pixels[p+1]=green; pixels[p+2]=blue; pixels[p+3]=255;
          }
        }
      }
    }
    ctx.putImageData(scene,0,0);
  }
  function paint(){
    if(!pending) {pending=true;requestAnimationFrame(draw);}
  }
  function turn(dx,dy){yaw+=dx;tilt=Math.max(-1.53,Math.min(1.53,tilt+dy));paint();}
  let start;
  canvas.onpointerdown=e=>{start=[e.clientX,e.clientY];canvas.setPointerCapture(e.pointerId);};
  canvas.onpointermove=e=>{
    if(!start || !canvas.hasPointerCapture(e.pointerId)) return;
    turn((start[0]-e.clientX)*.012,(e.clientY-start[1])*.012);start=[e.clientX,e.clientY];
  };
  canvas.onlostpointercapture=()=>start=null;
  canvas.onkeydown=e=>{
    const m={ArrowLeft:[-.2,0],ArrowRight:[.2,0],ArrowUp:[0,.18],ArrowDown:[0,-.18]}[e.key];
    if(m){e.preventDefault();turn(...m);}
  };
  new ResizeObserver(paint).observe(canvas);
  return (action,value)=>{
    if(action==='pod') pod=value+1;
    if(action==='zoom') zoom=Math.max(.75,Math.min(3.5,zoom*value));
    if(action==='reset'){yaw=.54;tilt=.31;zoom=1;gap=0;}
    if(action==='explode'){gap=value?95:0;if(value){tilt=.08;zoom=1.17;}}
    paint();
  };
}

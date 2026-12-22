(() => {
  document.querySelectorAll('#maskMosaic,[data-mask-mosaic]').forEach((canvas) => {
  if (!canvas || canvas.dataset.ready) return;
  canvas.dataset.ready = '1';
  const ctx = canvas.getContext('2d');
  const W = canvas.width, H = canvas.height;
  const off = document.createElement('canvas');
  off.width = W; off.height = H;
  const o = off.getContext('2d');

  function drawMask(c) {
    c.clearRect(0,0,W,H);
    c.save();
    c.translate(W/2, H/2 + 18);
    const s = Math.min(W/520, H/620) * 1.02;
    c.scale(s,s);

    // face base
    const skin = c.createLinearGradient(-160,-220,160,260);
    skin.addColorStop(0,'#f3e7d8'); skin.addColorStop(.5,'#ead7bf'); skin.addColorStop(1,'#d8bea1');
    c.fillStyle = skin;
    c.beginPath();
    c.moveTo(0,-245);
    c.bezierCurveTo(118,-242,168,-165,178,-55);
    c.bezierCurveTo(186,35,168,130,118,196);
    c.bezierCurveTo(82,242,34,268,0,276);
    c.bezierCurveTo(-34,268,-82,242,-118,196);
    c.bezierCurveTo(-168,130,-186,35,-178,-55);
    c.bezierCurveTo(-168,-165,-118,-242,0,-245);
    c.closePath(); c.fill();

    // cheeks
    c.fillStyle='rgba(210,120,110,.28)';
    c.beginPath(); c.ellipse(-92,55,48,78,-.2,0,Math.PI*2); c.fill();
    c.beginPath(); c.ellipse(92,55,48,78,.2,0,Math.PI*2); c.fill();
    c.fillStyle='rgba(255,170,150,.22)';
    c.beginPath(); c.ellipse(-92,60,30,48,-.2,0,Math.PI*2); c.fill();
    c.beginPath(); c.ellipse(92,60,30,48,.2,0,Math.PI*2); c.fill();

    // chin shadow
    c.fillStyle='rgba(120,80,60,.10)';
    c.beginPath(); c.moveTo(-90,170); c.quadraticCurveTo(0,270,90,170); c.quadraticCurveTo(0,235,-90,170); c.fill();

    // eyebrows
    c.strokeStyle='#3a2a22'; c.lineWidth=5; c.lineCap='round';
    c.beginPath(); c.moveTo(-150,-78); c.quadraticCurveTo(-95,-128,-34,-86); c.stroke();
    c.beginPath(); c.moveTo(150,-78); c.quadraticCurveTo(95,-128,34,-86); c.stroke();
    c.lineWidth=2.5;
    c.beginPath(); c.moveTo(-140,-66); c.quadraticCurveTo(-95,-112,-42,-74); c.stroke();
    c.beginPath(); c.moveTo(140,-66); c.quadraticCurveTo(95,-112,42,-74); c.stroke();

    // eyes (fsociety style)
    function eye(sx){
      c.save(); c.scale(sx,1);
      c.fillStyle='#111';
      c.beginPath();
      c.moveTo(34,-58);
      c.bezierCurveTo(72,-95,132,-84,150,-42);
      c.bezierCurveTo(136,-10,88,2,52,-14);
      c.bezierCurveTo(30,-26,24,-44,34,-58);
      c.closePath(); c.fill();
      // lower lid
      c.strokeStyle='#5a4a42'; c.lineWidth=2.2;
      c.beginPath(); c.moveTo(38,-30); c.quadraticCurveTo(90,0,142,-38); c.stroke();
      // upper crease
      c.strokeStyle='#6a5a52'; c.lineWidth=1.8;
      c.beginPath(); c.moveTo(30,-62); c.bezierCurveTo(75,-108,136,-95,156,-44); c.stroke();
      // sparkle
      c.fillStyle='rgba(255,255,255,.08)';
      c.beginPath(); c.ellipse(95,-45,18,8,-.4,0,Math.PI*2); c.fill();
      c.restore();
    }
    eye(1); eye(-1);

    // nose
    c.strokeStyle='#8a7668'; c.lineWidth=3; c.lineCap='round';
    c.beginPath(); c.moveTo(0,-86); c.lineTo(-16,58); c.quadraticCurveTo(-30,82,-10,90); c.stroke();
    c.beginPath(); c.moveTo(0,-86); c.lineTo(16,58); c.quadraticCurveTo(30,82,10,90); c.stroke();
    c.beginPath(); c.moveTo(-14,90); c.quadraticCurveTo(0,104,14,90); c.stroke();
    c.strokeStyle='rgba(120,90,75,.35)'; c.lineWidth=1.5;
    c.beginPath(); c.moveTo(-5,-20); c.lineTo(-2,55); c.stroke();
    c.beginPath(); c.moveTo(5,-20); c.lineTo(2,55); c.stroke();

    // mustache
    function mustache(sx){
      c.save(); c.scale(sx,1);
      const mg = c.createLinearGradient(0,80,140,150);
      mg.addColorStop(0,'#1a1412'); mg.addColorStop(1,'#3a2f2a');
      c.fillStyle=mg;
      c.beginPath();
      c.moveTo(4,98);
      c.bezierCurveTo(24,78,72,70,118,88);
      c.bezierCurveTo(152,100,170,122,162,148);
      c.bezierCurveTo(150,160,126,152,108,140);
      c.bezierCurveTo(82,126,58,122,36,128);
      c.bezierCurveTo(18,132,8,122,4,108);
      c.closePath(); c.fill();
      // curl tip
      c.beginPath();
      c.moveTo(145,118); c.bezierCurveTo(175,118,182,145,162,156); c.bezierCurveTo(150,162,138,152,142,138);
      c.bezierCurveTo(146,128,154,126,156,134); c.fill();
      // hair lines
      c.strokeStyle='rgba(90,70,60,.55)'; c.lineWidth=1.4;
      for(let i=0;i<7;i++){
        c.beginPath();
        c.moveTo(18+i*18,98+i*4);
        c.quadraticCurveTo(55+i*14,118+i*4,110-i*2,126+i*2);
        c.stroke();
      }
      c.restore();
    }
    mustache(1); mustache(-1);

    // smile
    c.strokeStyle='#7a6258'; c.lineWidth=3; c.lineCap='round';
    c.beginPath(); c.moveTo(-62,136); c.quadraticCurveTo(0,164,62,136); c.stroke();
    c.strokeStyle='#8d756a'; c.lineWidth=1.5;
    c.beginPath(); c.moveTo(-40,146); c.quadraticCurveTo(0,160,40,146); c.stroke();

    // goatee / soul patch
    const gg = c.createLinearGradient(0,150,0,260);
    gg.addColorStop(0,'#1b1513'); gg.addColorStop(1,'#3a2f2a');
    c.fillStyle=gg;
    c.beginPath();
    c.moveTo(-30,152);
    c.quadraticCurveTo(-40,190,-24,232);
    c.quadraticCurveTo(-8,266,0,272);
    c.quadraticCurveTo(8,266,24,232);
    c.quadraticCurveTo(40,190,30,152);
    c.quadraticCurveTo(0,170,-30,152);
    c.closePath(); c.fill();
    c.strokeStyle='rgba(90,70,60,.55)'; c.lineWidth=1.3;
    for(let i=-3;i<=3;i++){ c.beginPath(); c.moveTo(i*7,162); c.quadraticCurveTo(i*5,210,i*2,250-Math.abs(i)*6); c.stroke(); }

    // jaw line
    c.strokeStyle='rgba(110,85,70,.35)'; c.lineWidth=2;
    c.beginPath(); c.moveTo(-150,20); c.quadraticCurveTo(-120,170,0,268); c.quadraticCurveTo(120,170,150,20); c.stroke();

    c.restore();
  }

  drawMask(o);
  const img = o.getImageData(0,0,W,H).data;
  const particles = [];
  const gap = Math.max(3, Math.floor(W/160));
  for (let y=0;y<H;y+=gap){
    for (let x=0;x<W;x+=gap){
      const i = (y*W + x)*4;
      const a = img[i+3];
      if (a < 30) continue;
      const r = img[i], g = img[i+1], b = img[i+2];
      const bright = (r+g+b)/3;
      let col;
      if (bright < 55) col = Math.random() > 0.45 ? '#2de38a' : '#67f0ff';
      else if (bright < 120) col = Math.random() > 0.5 ? '#25b86f' : '#2a8fd6';
      else if (bright < 190) col = Math.random() > 0.4 ? '#dbeaf6' : '#8fffd0';
      else col = Math.random() > 0.3 ? '#f4efe8' : '#b8fff0';
      const size = bright < 55 ? (gap*0.62) : (bright < 150 ? (gap*0.52) : (gap*0.45));
      particles.push({ x: Math.random()*W, y: Math.random()*H, ox:x, oy:y, vx:0, vy:0, size, col, alpha: 0.55 + Math.random()*0.45, bright });
    }
  }

  let mouse = {x:-9999,y:-9999,active:false};
  function setMouse(e){
    const r = canvas.getBoundingClientRect();
    const scaleX = W / r.width, scaleY = H / r.height;
    mouse.x = (e.clientX - r.left) * scaleX;
    mouse.y = (e.clientY - r.top) * scaleY;
    mouse.active = true;
  }
  function clearMouse(){ mouse.active=false; mouse.x=-9999; mouse.y=-9999; }
  canvas.addEventListener('mousemove', setMouse);
  canvas.addEventListener('mouseleave', clearMouse);
  canvas.addEventListener('touchmove', (e)=>{ if(e.touches[0]){ setMouse(e.touches[0]); e.preventDefault(); } }, {passive:false});
  canvas.addEventListener('touchend', clearMouse);

  let t = 0;
  function frame(){
    t += 0.016;
    ctx.clearRect(0,0,W,H);
    // subtle scanlines
    ctx.fillStyle = 'rgba(0,0,0,0.16)';
    for(let y=0;y<H;y+=4){ ctx.fillRect(0,y,W,1); }
    // glitch bars
    if (Math.random() > 0.985) {
      const gy = Math.random()*H, gh = 6+Math.random()*18;
      ctx.fillStyle = 'rgba(103,240,255,0.08)';
      ctx.fillRect(0,gy,W,gh);
    }

    for (const p of particles){
      let dx = p.x - mouse.x;
      let dy = p.y - mouse.y;
      let dist = Math.sqrt(dx*dx + dy*dy) || 1;
      const radius = 95;
      if (mouse.active && dist < radius){
        const force = (radius - dist) / radius;
        const angle = Math.atan2(dy,dx);
        const push = force * 18;
        p.vx += Math.cos(angle) * push;
        p.vy += Math.sin(angle) * push;
      }
      // spring back
      p.vx += (p.ox - p.x) * 0.038;
      p.vy += (p.oy - p.y) * 0.038;
      p.vx *= 0.82;
      p.vy *= 0.82;
      p.x += p.vx;
      p.y += p.vy;

      // tiny idle shimmer
      const shimmer = (p.bright < 70) ? (Math.sin(t*2 + p.ox*0.03)*0.12) : 0;
      ctx.globalAlpha = Math.max(0.2, Math.min(1, p.alpha + shimmer));
      ctx.fillStyle = p.col;
      ctx.fillRect(p.x, p.y, p.size, p.size);
    }
    ctx.globalAlpha = 1;
    requestAnimationFrame(frame);
  }
  particles.forEach(p=>{ p.x = p.ox + (Math.random()-0.5)*260; p.y = p.oy + (Math.random()-0.5)*260; });
  requestAnimationFrame(frame);
  });
})();

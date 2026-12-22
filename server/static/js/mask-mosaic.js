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
    c.translate(W/2, H/2 + 10);
    const s = Math.min(W/520, H/620) * 1.05;
    c.scale(s,s);
    // face
    c.fillStyle = '#fff';
    c.beginPath();
    c.moveTo(0,-230);
    c.bezierCurveTo(120,-225,170,-150,175,-40);
    c.bezierCurveTo(178,60,150,150,90,210);
    c.bezierCurveTo(55,235,20,250,0,255);
    c.bezierCurveTo(-20,250,-55,235,-90,210);
    c.bezierCurveTo(-150,150,-178,60,-175,-40);
    c.bezierCurveTo(-170,-150,-120,-225,0,-230);
    c.closePath();
    c.fill();
    // cheeks shading
    c.fillStyle = '#d8d8d8';
    c.beginPath(); c.ellipse(-95,40,55,95, -0.15,0,Math.PI*2); c.fill();
    c.beginPath(); c.ellipse(95,40,55,95, 0.15,0,Math.PI*2); c.fill();
    // eyes
    c.fillStyle = '#0a0a0a';
    function eye(sx){
      c.save(); c.scale(sx,1);
      c.beginPath();
      c.moveTo(35,-55);
      c.bezierCurveTo(70,-85,125,-75,140,-35);
      c.bezierCurveTo(125,-10,75,-5,45,-20);
      c.bezierCurveTo(30,-30,28,-45,35,-55);
      c.closePath(); c.fill();
      // eye lid line
      c.strokeStyle='#777'; c.lineWidth=2;
      c.beginPath(); c.moveTo(30,-48); c.bezierCurveTo(70,-95,130,-82,148,-35); c.stroke();
      c.restore();
    }
    eye(1); eye(-1);
    // eyebrows
    c.strokeStyle='#444'; c.lineWidth=4;
    c.beginPath(); c.moveTo(-145,-70); c.quadraticCurveTo(-90,-110,-35,-78); c.stroke();
    c.beginPath(); c.moveTo(145,-70); c.quadraticCurveTo(90,-110,35,-78); c.stroke();
    // nose
    c.strokeStyle='#777'; c.lineWidth=3;
    c.beginPath(); c.moveTo(0,-70); c.lineTo(-18,55); c.quadraticCurveTo(-28,75,-10,82); c.stroke();
    c.beginPath(); c.moveTo(0,-70); c.lineTo(18,55); c.quadraticCurveTo(28,75,10,82); c.stroke();
    c.beginPath(); c.moveTo(-10,82); c.quadraticCurveTo(0,92,10,82); c.stroke();
    // mustache
    c.fillStyle = '#1a1a1a';
    function mustache(sx){
      c.save(); c.scale(sx,1);
      c.beginPath();
      c.moveTo(5,95);
      c.bezierCurveTo(25,80,70,75,120,95);
      c.bezierCurveTo(145,105,155,125,145,140);
      c.bezierCurveTo(120,130,80,120,45,125);
      c.bezierCurveTo(25,128,10,120,5,110);
      c.closePath(); c.fill();
      // curls
      c.strokeStyle='#1a1a1a'; c.lineWidth=3;
      for(let i=0;i<4;i++){ c.beginPath(); c.moveTo(40+i*25,100+i*5); c.quadraticCurveTo(70+i*20,120+i*8,120-i*5,125+i*2); c.stroke(); }
      c.restore();
    }
    mustache(1); mustache(-1);
    // mouth/smile line
    c.strokeStyle='#666'; c.lineWidth=2.5;
    c.beginPath(); c.moveTo(-55,130); c.quadraticCurveTo(0,150,55,130); c.stroke();
    // goatee
    c.fillStyle='#1a1a1a';
    c.beginPath();
    c.moveTo(-28,150); c.quadraticCurveTo(-35,185,-20,225); c.quadraticCurveTo(0,250,20,225);
    c.quadraticCurveTo(35,185,28,150); c.quadraticCurveTo(0,165,-28,150); c.closePath(); c.fill();
    c.strokeStyle='#333'; c.lineWidth=2;
    for(let i=-2;i<=2;i++){ c.beginPath(); c.moveTo(i*8,160); c.lineTo(i*5,220-Math.abs(i)*8); c.stroke(); }
    // chin line
    c.strokeStyle='#8a8a8a'; c.lineWidth=2;
    c.beginPath(); c.moveTo(-70,170); c.quadraticCurveTo(0,245,70,170); c.stroke();
    c.restore();
  }

  drawMask(o);
  const img = o.getImageData(0,0,W,H).data;
  const particles = [];
  const gap = 4; // sampling step -> ~thousands of particles
  for (let y=0;y<H;y+=gap){
    for (let x=0;x<W;x+=gap){
      const i = (y*W + x)*4;
      const a = img[i+3];
      if (a < 40) continue;
      const r = img[i], g = img[i+1], b = img[i+2];
      const bright = (r+g+b)/3;
      // colorize to hacker palette
      let col;
      if (bright < 60) col = Math.random() > 0.5 ? '#2de38a' : '#67f0ff';
      else if (bright < 150) col = Math.random() > 0.5 ? '#1a9a66' : '#2a7fb8';
      else col = Math.random() > 0.3 ? '#d7e8f5' : '#7fffd4';
      const size = bright < 60 ? 2.2 : (bright < 150 ? 1.8 : 1.6);
      particles.push({
        x: Math.random()*W, y: Math.random()*H,
        ox: x, oy: y,
        vx:0, vy:0, size, col,
        alpha: 0.55 + Math.random()*0.45
      });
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

  function frame(){
    ctx.clearRect(0,0,W,H);
    // subtle scanlines
    ctx.fillStyle = 'rgba(0,0,0,0.18)';
    for(let y=0;y<H;y+=4){ ctx.fillRect(0,y,W,1); }

    for (const p of particles){
      let dx = p.x - mouse.x;
      let dy = p.y - mouse.y;
      let dist = Math.sqrt(dx*dx + dy*dy) || 1;
      const radius = 90;
      if (mouse.active && dist < radius){
        const force = (radius - dist) / radius;
        const angle = Math.atan2(dy,dx);
        const push = force * 18;
        p.vx += Math.cos(angle) * push;
        p.vy += Math.sin(angle) * push;
      }
      // spring back
      p.vx += (p.ox - p.x) * 0.035;
      p.vy += (p.oy - p.y) * 0.035;
      p.vx *= 0.82;
      p.vy *= 0.82;
      p.x += p.vx;
      p.y += p.vy;

      ctx.globalAlpha = p.alpha;
      ctx.fillStyle = p.col;
      ctx.fillRect(p.x, p.y, p.size, p.size);
    }
    ctx.globalAlpha = 1;
    requestAnimationFrame(frame);
  }
  // intro animation: start scattered
  particles.forEach(p=>{ p.x = p.ox + (Math.random()-0.5)*220; p.y = p.oy + (Math.random()-0.5)*220; });
  requestAnimationFrame(frame);
  });
})();

(function initRomanticCosmos() {
  const canvas = document.createElement('canvas');
  Object.assign(canvas.style, {
    position: 'fixed', top: '0', left: '0', width: '100vw', height: '100vh',
    pointerEvents: 'none', zIndex: '0'
  });
  document.body.prepend(canvas);

  const ctx = canvas.getContext('2d');
  let w, h, angle = 0;

  function resize() {
    w = canvas.width = window.innerWidth;
    h = canvas.height = window.innerHeight;
  }
  window.addEventListener('resize', resize);
  resize();

  const nebulas = [
    { x: 0.2, y: 0.25, r: 340, color: 'rgba(244, 143, 177, 0.32)', vx: 0.0004, vy: 0.0003 },
    { x: 0.8, y: 0.2,  r: 380, color: 'rgba(186, 152, 245, 0.32)', vx: -0.0003, vy: 0.0004 },
    { x: 0.5, y: 0.8,  r: 400, color: 'rgba(255, 196, 158, 0.35)', vx: 0.0003, vy: -0.0003 }
  ];

  const stars = Array.from({ length: 40 }, () => ({
    x: Math.random(), y: Math.random(),
    size: Math.random() * 3 + 1.5,
    speedY: -(Math.random() * 0.0005 + 0.0002),
    phase: Math.random() * 6.28
  }));

  function animate() {
    ctx.clearRect(0, 0, w, h);

    nebulas.forEach(n => {
      n.x += n.vx; n.y += n.vy;
      if (n.x < 0.1 || n.x > 0.9) n.vx *= -1;
      if (n.y < 0.1 || n.y > 0.9) n.vy *= -1;
      const gx = n.x * w, gy = n.y * h;
      const grad = ctx.createRadialGradient(gx, gy, 10, gx, gy, n.r);
      grad.addColorStop(0, n.color);
      grad.addColorStop(1, 'rgba(255,255,255,0)');
      ctx.fillStyle = grad;
      ctx.beginPath(); ctx.arc(gx, gy, n.r, 0, Math.PI * 2); ctx.fill();
    });

    angle += 0.0015;
    ctx.save();
    ctx.translate(w * 0.5, h * 0.5);
    ctx.rotate(angle);
    ctx.strokeStyle = 'rgba(217, 107, 138, 0.2)';
    ctx.lineWidth = 1.5;
    [260, 340].forEach((rad, i) => {
      ctx.setLineDash(i === 1 ? [8, 8] : []);
      ctx.beginPath(); ctx.arc(0, 0, rad, 0, Math.PI * 2); ctx.stroke();
    });
    ctx.restore();

    stars.forEach(s => {
      s.y += s.speedY;
      s.phase += 0.04;
      if (s.y < 0) { s.y = 1; s.x = Math.random(); }
      ctx.fillStyle = `rgba(217, 107, 138, ${0.35 + 0.55 * Math.sin(s.phase)})`;
      ctx.beginPath();
      ctx.arc(s.x * w, s.y * h, s.size, 0, Math.PI * 2);
      ctx.fill();
    });

    requestAnimationFrame(animate);
  }
  animate();
})();

/* ============================================
   ANIMATIONS ENGINE — Particles, Rain, Clouds, Floating Icons
   ============================================ */

(function () {
  'use strict';

  // ---------- Particle System (Stars/Wind) ----------
  class ParticleSystem {
    constructor(canvas) {
      this.canvas = canvas;
      this.ctx = canvas.getContext('2d');
      this.particles = [];
      this.maxParticles = 80;
      this.resize();
      window.addEventListener('resize', () => this.resize());
    }

    resize() {
      this.canvas.width = window.innerWidth;
      this.canvas.height = window.innerHeight;
    }

    createParticle() {
      return {
        x: Math.random() * this.canvas.width,
        y: Math.random() * this.canvas.height,
        size: Math.random() * 2 + 0.5,
        speedX: (Math.random() - 0.5) * 0.3,
        speedY: (Math.random() - 0.5) * 0.15,
        opacity: Math.random() * 0.5 + 0.1,
        pulse: Math.random() * Math.PI * 2,
        pulseSpeed: Math.random() * 0.02 + 0.005,
        hue: Math.random() * 60 + 200 // blue-purple range
      };
    }

    update() {
      while (this.particles.length < this.maxParticles) {
        this.particles.push(this.createParticle());
      }

      this.particles.forEach(p => {
        p.x += p.speedX;
        p.y += p.speedY;
        p.pulse += p.pulseSpeed;

        // Wrap around edges
        if (p.x < 0) p.x = this.canvas.width;
        if (p.x > this.canvas.width) p.x = 0;
        if (p.y < 0) p.y = this.canvas.height;
        if (p.y > this.canvas.height) p.y = 0;
      });
    }

    draw() {
      this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);

      this.particles.forEach(p => {
        const currentOpacity = p.opacity * (0.5 + 0.5 * Math.sin(p.pulse));
        const currentSize = p.size * (0.8 + 0.2 * Math.sin(p.pulse));

        this.ctx.beginPath();
        this.ctx.arc(p.x, p.y, currentSize, 0, Math.PI * 2);
        this.ctx.fillStyle = `hsla(${p.hue}, 80%, 75%, ${currentOpacity})`;
        this.ctx.fill();

        // Glow effect
        if (p.size > 1.2) {
          this.ctx.beginPath();
          this.ctx.arc(p.x, p.y, currentSize * 3, 0, Math.PI * 2);
          this.ctx.fillStyle = `hsla(${p.hue}, 80%, 75%, ${currentOpacity * 0.1})`;
          this.ctx.fill();
        }
      });
    }

    animate() {
      this.update();
      this.draw();
      requestAnimationFrame(() => this.animate());
    }
  }

  // ---------- Rain System ----------
  class RainSystem {
    constructor(canvas) {
      this.canvas = canvas;
      this.ctx = canvas.getContext('2d');
      this.drops = [];
      this.splashes = [];
      this.maxDrops = 200;
      this.active = false;
      this.resize();
      window.addEventListener('resize', () => this.resize());
    }

    resize() {
      this.canvas.width = window.innerWidth;
      this.canvas.height = window.innerHeight;
    }

    start() {
      this.active = true;
      this.animate();
    }

    stop() {
      this.active = false;
    }

    createDrop() {
      return {
        x: Math.random() * this.canvas.width,
        y: -20,
        length: Math.random() * 20 + 10,
        speed: Math.random() * 8 + 12,
        opacity: Math.random() * 0.3 + 0.15,
        width: Math.random() * 1.5 + 0.5
      };
    }

    createSplash(x, y) {
      const particles = [];
      for (let i = 0; i < 3; i++) {
        particles.push({
          x, y,
          speedX: (Math.random() - 0.5) * 3,
          speedY: -(Math.random() * 2 + 1),
          size: Math.random() * 1.5 + 0.5,
          life: 1,
          decay: Math.random() * 0.05 + 0.03
        });
      }
      return particles;
    }

    update() {
      // Add new drops
      while (this.drops.length < this.maxDrops) {
        this.drops.push(this.createDrop());
      }

      // Update drops
      this.drops.forEach((drop, i) => {
        drop.y += drop.speed;
        drop.x += 1.5; // Wind effect

        if (drop.y > this.canvas.height) {
          this.splashes.push(...this.createSplash(drop.x, this.canvas.height));
          this.drops[i] = this.createDrop();
        }
      });

      // Update splashes
      this.splashes = this.splashes.filter(s => {
        s.x += s.speedX;
        s.y += s.speedY;
        s.speedY += 0.1; // gravity
        s.life -= s.decay;
        return s.life > 0;
      });
    }

    draw() {
      this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);

      // Draw drops
      this.drops.forEach(drop => {
        this.ctx.beginPath();
        this.ctx.moveTo(drop.x, drop.y);
        this.ctx.lineTo(drop.x + 1.5, drop.y + drop.length);
        this.ctx.strokeStyle = `rgba(174, 210, 255, ${drop.opacity})`;
        this.ctx.lineWidth = drop.width;
        this.ctx.stroke();
      });

      // Draw splashes
      this.splashes.forEach(s => {
        this.ctx.beginPath();
        this.ctx.arc(s.x, s.y, s.size, 0, Math.PI * 2);
        this.ctx.fillStyle = `rgba(174, 210, 255, ${s.life * 0.4})`;
        this.ctx.fill();
      });
    }

    animate() {
      if (!this.active) return;
      this.update();
      this.draw();
      requestAnimationFrame(() => this.animate());
    }
  }

  // ---------- Floating Icons Generator ----------
  function createFloatingIcons() {
    const container = document.querySelector('.floating-icons-container');
    if (!container) return;

    const icons = ['☀️', '🌤', '⛅', '🌧', '⛈', '🌪', '❄️', '🌈', '💨', '🌡'];
    const count = 12;

    for (let i = 0; i < count; i++) {
      const icon = document.createElement('div');
      icon.className = 'floating-icon';
      icon.textContent = icons[Math.floor(Math.random() * icons.length)];
      icon.style.left = Math.random() * 100 + '%';
      icon.style.fontSize = (Math.random() * 1.5 + 1.2) + 'rem';
      icon.style.animationDuration = (Math.random() * 25 + 20) + 's';
      icon.style.animationDelay = -(Math.random() * 30) + 's';
      container.appendChild(icon);
    }
  }

  // ---------- Scroll Reveal (Intersection Observer) ----------
  function initScrollReveal() {
    const observer = new IntersectionObserver((entries) => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          entry.target.classList.add('visible');
        }
      });
    }, { threshold: 0.1, rootMargin: '0px 0px -50px 0px' });

    document.querySelectorAll('.reveal').forEach(el => observer.observe(el));
  }

  // ---------- Init ----------
  function init() {
    // Particle background
    const particleCanvas = document.getElementById('particle-canvas');
    if (particleCanvas) {
      const ps = new ParticleSystem(particleCanvas);
      ps.animate();
    }

    // Rain effect (activate on weather result pages with rain condition)
    const rainCanvas = document.getElementById('rain-canvas');
    if (rainCanvas) {
      const rs = new RainSystem(rainCanvas);
      rs.start();
    }

    // Floating icons
    createFloatingIcons();

    // Scroll reveal
    initScrollReveal();
  }

  // Run on DOM ready
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }

  // Expose rain system for dynamic activation
  window.AnimEngine = { RainSystem, ParticleSystem };
})();

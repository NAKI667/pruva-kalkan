(() => {
  'use strict';

  const labels = {
    tr: ['Güvenlik', 'Veri analizi', 'Uyum', 'Filo', 'Müşteri'],
    en: ['Security', 'Analysis', 'Compliance', 'Fleet', 'Customer'],
  };
  const icons = [
    '<path d="M12 2 3.8 5v6c0 5.5 4.7 9.4 8.2 11 3.5-1.6 8.2-5.5 8.2-11V5Z M8.3 11.8l2.6 2.6 5-5.2"/>',
    '<path d="M3 21h18M5 17v-3m7 3V9m7 8v-6M3 10l7-6 5 2 5-4m-4 0h4v4"/>',
    '<path d="M8 4H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V6a2 2 0 0 0-2-2h-2M8 13l3 3 5-6"/><rect x="8" y="2" width="8" height="4" rx="1.6"/>',
    '<path d="M6 11V6h12v5m-8-5V2h4v4M6 18l-3-6 9-3 9 3-3 6m-6-9v8M2 21q2.5 1.4 5-1 2.5 2.4 5 0 2.5 2.4 5 0 2.5 2.4 5 1"/>',
    '<path d="M3 13v-2a9 9 0 0 1 18 0v5a5 5 0 0 1-5 5h-3"/><rect x="3" y="11" width="4.5" height="7" rx="2"/><rect x="16.5" y="11" width="4.5" height="7" rx="2"/><path d="M11 21h2"/>',
  ];
  const point = (angle, r) => {
    const a = angle * Math.PI / 180;
    return [r * Math.sin(a), -r * Math.cos(a)].map(v => +v.toFixed(2));
  };
  const wrap = n => (n % 360 + 360) % 360;
  const nearest = a => Math.round(wrap(a) / 72) % 5;

  function bezel() {
    let html = '<circle r="222" class="pk-rim"/><circle r="202" class="pk-rim"/>';
    for (let a = 0; a < 360; a += 2) {
      const major = a % 30 === 0;
      const medium = a % 10 === 0;
      html += '<path transform="rotate(' + a + ')" d="M0 -219V-' +
        (major ? 204 : medium ? 208 : 213) + '" class="' +
        (major ? 'pk-major' : medium ? 'pk-medium' : 'pk-minor') + '"/>';
      if (!major) continue;
      const [x, y] = point(a, 237);
      if (a % 90 === 0) {
        html += '<text class="pk-direction" x="' + x + '" y="' + (y + 6) + '">' + 'NESW'[a / 90] + '</text>';
      } else {
        html += '<text class="pk-degree" x="' + x + '" y="' + (y + 4) + '">' + a + '°</text>';
      }
    }
    return html;
  }

  function rose() {
    let html = '<circle r="92" class="pk-rim"/><circle r="78" class="pk-ring"/>';
    for (let a = 0; a < 360; a += 22.5) {
      const r = a % 90 === 0 ? 84 : a % 45 === 0 ? 66 : 47;
      html += '<g transform="rotate(' + a + ')"><path fill="var(--rose-front,#d4dbe9)" d="M0 0V-' + r +
        'L-9 -10Z"/><path fill="var(--rose-back,#e9edf5)" d="M0 0V-' + r + 'L9 -10Z"/></g>';
    }
    return html;
  }

  function sector(icon, i) {
    const a = i * 72;
    const [x, y] = point(a, [148, 154, 139, 139, 148][i]);
    const d = 'M' + point(a - 35.5, 197) + 'A197 197 0 0 1 ' + point(a + 35.5, 197) +
      'L' + point(a + 35, 99) + 'A99 99 0 0 0 ' + point(a - 35, 99) + 'Z';
    return '<g class="pk-sector" role="radio" data-index="' + i + '">' +
      '<path class="pk-wedge" d="' + d + '"/>' +
      '<g class="pk-icon" transform="translate(' + (x - 17) + ' ' + (y - 30) + ') scale(1.41667)">' +
      icon + '</g><text x="' + x + '" y="' + (y + 29) + '"></text></g>';
  }

  window.createCompass = function createCompass(container, onSelect, onGrab) {
    const root = document.createElement('div');
    root.className = 'pk-compass';
    root.innerHTML = '<svg viewBox="-250 -250 500 500" role="radiogroup">' +
      '<g aria-hidden="true">' + bezel() + rose() + '</g>' +
      icons.map(sector).join('') +
      '<g aria-hidden="true" class="pk-needle">' +
      '<path fill="#fff" stroke="#fff" stroke-width="5" stroke-linejoin="round" d="M0 -102 16 0 0 77 -16 0Z"/>' +
      '<path fill="var(--tail-front,#172644)" d="M0 77 -16 0H0Z"/><path fill="var(--tail-back,#58667d)" d="M0 77 16 0H0Z"/>' +
      '<path fill="#6d28d9" d="M0 -102 16 0H0Z"/><path fill="#9559f5" d="M0 -102 -16 0H0Z"/>' +
      '<path fill="#fff" d="M0 -82 2 -27H-2Z" opacity=".82"/>' +
      '<circle r="19" fill="#172644"/><circle r="15" fill="#fff"/><circle r="10" fill="#dce2ed"/>' +
      '<circle r="6" fill="#172644"/><circle cx="-1.5" cy="-1.5" r="1.8" fill="#fff"/></g></svg>';
    container.append(root);
    const svg = root.firstElementChild;
    const needle = svg.querySelector('.pk-needle');
    const sectors = [...svg.querySelectorAll('.pk-sector')];
    let current = 0, lang = 'tr', angle = 0, drag = null, unlocked = 0;

    function rotate(target) {
      // Accumulate the shorter arc across the north bearing as well.
      angle += wrap(target - angle + 180) - 180;
      needle.style.transform = 'rotate(' + angle + 'deg)';
    }

    function update(index, language = lang, count = unlocked) {
      unlocked = count;
      if (!Number.isInteger(index) || index < 0 || index >= sectors.length) return;
      current = index;
      lang = language === 'en' ? 'en' : 'tr';
      root.lang = lang;
      svg.setAttribute('aria-label', lang === 'tr' ? 'Ajan seçimi' : 'Agent selection');
      sectors.forEach((item, i) => {
        const label = labels[lang][i];
        item.setAttribute('aria-checked', String(i === current));
        item.dataset.revealed = String(i < unlocked);
        item.setAttribute('tabindex', i === current ? '0' : '-1');
        item.setAttribute('aria-label', label + (i < unlocked ? '' :
          lang === 'tr' ? ', karar bekleniyor' : ', decision pending'));
        item.querySelector('text').textContent = label;
      });
      rotate(index * 72);
    }

    function select(i) {
      update(i);
      sectors[i].focus({ preventScroll: true });
      if (typeof onSelect === 'function') onSelect(i);
    }

    function bearing(event) {
      const box = svg.getBoundingClientRect();
      const x = event.clientX - box.left - box.width / 2;
      const y = event.clientY - box.top - box.height / 2;
      const r = Math.hypot(x, y) / box.width;
      return { angle: Math.atan2(x, -y) * 180 / Math.PI, r };
    }

    // Handle taps and drags here, without synthesizing a second mouse gesture.
    svg.addEventListener('touchstart', e => {
      if (drag && e.cancelable) e.preventDefault();
    }, { passive: false });
    svg.addEventListener('pointerdown', e => {
      if (drag || !e.isPrimary || e.button !== 0 || bearing(e).r > .5) return;
      onGrab?.();
      drag = { id: e.pointerId, x: e.clientX, y: e.clientY, moved: false };
      svg.setPointerCapture(e.pointerId);
    });
    svg.addEventListener('pointermove', e => {
      if (drag?.id !== e.pointerId) return;
      if (!drag.moved && Math.hypot(e.clientX - drag.x, e.clientY - drag.y) < 5) return;
      drag.moved = true;
      root.classList.add('pk-dragging');
      const pos = bearing(e);
      if (pos.r > .04) {
        rotate(pos.angle);
        root.dataset.pointing = String(nearest(pos.angle));
      }
    });
    svg.addEventListener('pointerup', e => {
      if (drag?.id !== e.pointerId) return;
      const pos = bearing(e);
      const moved = drag.moved;
      drag = null;
      delete root.dataset.pointing;
      root.classList.remove('pk-dragging');
      if (moved || pos.r > .04) select(nearest(pos.r > .04 ? pos.angle : angle));
    });
    function cancel() {
      if (!drag) return;
      drag = null;
      delete root.dataset.pointing;
      root.classList.remove('pk-dragging');
      rotate(current * 72);
    }
    svg.addEventListener('pointercancel', cancel);
    svg.addEventListener('lostpointercapture', cancel);
    svg.addEventListener('click', e => {
      // Assistive technology may dispatch a click without any pointer events.
      const item = e.target.closest('.pk-sector');
      if (e.detail === 0 && item) select(Number(item.dataset.index));
    });
    svg.addEventListener('keydown', e => {
      const steps = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 };
      if (e.key in steps) select((current + steps[e.key] + sectors.length) % sectors.length);
      else if (e.key === 'Home') select(0);
      else if (e.key === 'End') select(sectors.length-1);
      else if (e.key === ' ' || e.key === 'Enter') select(Number(e.target.dataset.index ?? current));
      else return;
      e.preventDefault();
    });
    update(0);
    return { update, destroy() { root.remove(); } };
  };
})();

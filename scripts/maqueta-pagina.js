// SPDX-License-Identifier: AGPL-3.0-or-later
// La comprobación de la maqueta que corre dentro de la página (ADR 0041): una función que devuelve la lista de
// fallos. La usan `revisar-maqueta.js` (probar-web, en el portátil) y `revisar-maqueta.py` (cada madrugada, en el
// NAS, sobre la vista previa); qué mira, en la cabecera de `revisar-maqueta.js`.
() => {
    const fallos = [];
    document.querySelectorAll('[data-maqueta-fallo]').forEach(x => delete x.dataset.maquetaFallo);
    const vis = el => { const s = getComputedStyle(el); const b = el.getBoundingClientRect(); return s.display !== 'none' && s.visibility !== 'hidden' && b.width > 0 && b.height > 0; };
    // Lo que está dentro de un desplegable cerrado no se ve, aunque el navegador le dé medidas (Chrome, con
    // content-visibility): «Lo que aparece en pantalla» de «La semana en vídeo»
    const plegado = el => !!el.closest('details:not([open]) > :not(summary)');
    const nombre = el => (el.closest('section[class*="sec-"], section, article')?.className || el.tagName).toString().slice(0, 40);
    const fondoTexto = el => { let m = el.getBoundingClientRect().top; const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
      while (w.nextNode()) { const n = w.currentNode; if (!n.textContent.trim() || !vis(n.parentElement) || plegado(n.parentElement)) continue; const rg = document.createRange(); rg.selectNodeContents(n);
        // Lo que recorta una entradilla recortada (line-clamp) no se ve: cuenta solo hasta su borde
        let tope = Infinity; for (let a = n.parentElement; a && a !== el.parentElement; a = a.parentElement) if (getComputedStyle(a).overflow !== 'visible') tope = Math.min(tope, a.getBoundingClientRect().bottom);
        for (const x of rg.getClientRects()) m = Math.max(m, Math.min(x.bottom, tope)); }
      // Lo que se ve sin texto también llega hasta donde acaba: dibujos, imágenes y vídeos, también si es el propio
      // hijo de la rejilla (el vídeo de «La semana en vídeo»)
      for (const f of [el, ...el.querySelectorAll('figure, img, svg, video')]) if (f.matches('figure, img, svg, video') && vis(f)) m = Math.max(m, f.getBoundingClientRect().bottom);
      return m; };
    // Huecos en filas: hijos de una rejilla agrupados por su línea superior
    for (const g of document.querySelectorAll('main *')) {
      const s = getComputedStyle(g);
      if (s.display !== 'grid' || !g.children.length || !vis(g)) continue;
      if (g.closest('.ilu, svg, .vineta, figure')) continue;
      const filas = {};
      for (const c of g.children) { if (!vis(c)) continue; const t = Math.round(c.getBoundingClientRect().top / 8); (filas[t] = filas[t] || []).push(c); }
      // Fila incompleta: la última fila de piezas no llega al borde derecho de la rejilla (columnas vacías)
      const piezas = [...g.children].filter(c => vis(c) && /^(ARTICLE|SECTION|ASIDE)$/.test(c.tagName));
      if (piezas.length && piezas.length === [...g.children].filter(vis).length) {
        const ult = Object.values(filas).at(-1).filter(c => piezas.includes(c));
        const dcha = Math.max(...ult.map(c => c.getBoundingClientRect().right));
        const falta = g.getBoundingClientRect().right - dcha;
        if (falta > 90) g.dataset.maquetaFallo = '1';
        if (falta > 90) fallos.push(`fila incompleta (${ult.length} de ${getComputedStyle(g).gridTemplateColumns.split(' ').length} columnas, ${Math.round(falta)} px vacíos) en ${nombre(g)} (${g.className.toString().slice(0, 30)})`);
      }
      // Una columna que acompaña al bajar (position: sticky, como el calendario de la hemeroteca) no deja hueco:
      // a su lado se va leyendo la otra columna y la fija se mueve con ella (ADR 0053)
      const fija = c => [c, ...c.querySelectorAll('*')].some(x => getComputedStyle(x).position === 'sticky');
      for (const fila of Object.values(filas)) {
        if (fila.length < 2 || fila.some(fija)) continue;
        const fondos = fila.map(fondoTexto); const d = Math.max(...fondos) - Math.min(...fondos);
        if (d > 90) g.dataset.maquetaFallo = '1';
        if (d > 90) fallos.push(`hueco de ${Math.round(d)} px en ${nombre(g)} (${g.className.toString().slice(0, 30)})`);
        // Solo los dibujos que empiezan a la misma altura forman fila: el de la apertura, debajo de su titular, no se
        // compara con el de la pieza que va a su lado (ADR 0115)
        const porAltura = {};
        for (const x of fila.map(c => c.querySelector(':scope > .ilu, :scope > figure')).filter(x => x && vis(x))) {
          const r = x.getBoundingClientRect(); (porAltura[Math.round(r.top / 8)] = porAltura[Math.round(r.top / 8)] || []).push(Math.round(r.height)); }
        for (const ilus of Object.values(porAltura))
          if (ilus.length > 1 && Math.max(...ilus) - Math.min(...ilus) > 4) fallos.push(`miniaturas de ${ilus.join('/')} px en ${nombre(g)}`);
      }
    }
    // Fechas solas en su línea o pisando otro texto
    const tamanos = new Set();
    for (const f of document.querySelectorAll('main .fecha-pieza')) {
      if (!vis(f) || f.closest('.breve, li, .semana-rotulo')) continue;
      tamanos.add(getComputedStyle(f).fontSize);
      if (f.classList.contains('lectura')) continue;   // el tiempo de lectura del reportaje, en su línea tras la entradilla
      const R = f.getBoundingClientRect(); const caja = f.closest('article, section, header, li, .texto') || f.parentElement;
      let junto = false; const w = document.createTreeWalker(caja, NodeFilter.SHOW_TEXT);
      while (w.nextNode()) { const n = w.currentNode; if (f.contains(n) || !n.textContent.trim() || !vis(n.parentElement)) continue;
        const rg = document.createRange(); rg.selectNodeContents(n);
        for (const x of rg.getClientRects()) {
          const vert = x.top < R.bottom - 2 && x.bottom > R.top + 2;
          if (vert) junto = true;
          if (vert && x.left < R.right - 1 && x.right > R.left + 1) fallos.push(`la fecha pisa «${n.textContent.trim().slice(0, 30)}» en ${nombre(f)}`);
        } }
      for (const ico of caja.querySelectorAll('svg.ico')) { const x = ico.getBoundingClientRect(); if (vis(ico) && !f.contains(ico) && x.top < R.bottom - 2 && x.bottom > R.top + 2) junto = true; }
      if (!junto) fallos.push(`fecha sola en su línea («${f.textContent.trim()}») en ${nombre(f)}`);
    }
    if (tamanos.size > 1) fallos.push(`fechas de distinto tamaño: ${[...tamanos].join(', ')}`);
    // Bloques seguidos que casi se tocan
    for (const m of document.querySelectorAll('main')) {
      const hs = [...m.children].filter(x => vis(x) && /^(SECTION|DIV|ASIDE|ARTICLE)$/.test(x.tagName));
      for (let i = 1; i < hs.length; i++) {
        const d = hs[i].getBoundingClientRect().top - hs[i - 1].getBoundingClientRect().bottom;
        if (d < 12 && hs[i].getBoundingClientRect().left < hs[i - 1].getBoundingClientRect().right) fallos.push(`pegados (${Math.round(d)} px): ${nombre(hs[i - 1])} y ${nombre(hs[i])}`);
      }
    }
    // Cabecera de una pieza sin dibujo que no llena el ancho de la página
    for (const c of document.querySelectorAll('.cabeza-pieza')) {
      if (!vis(c) || c.querySelector(':scope > .ilu')) continue;
      for (const t of c.querySelectorAll('.titular, .entradilla')) {
        if (!vis(t) || getComputedStyle(t).columnCount !== 'auto') continue;
        const rg = document.createRange(); rg.selectNodeContents(t); const anchos = [...rg.getClientRects()].map(x => x.right);
        const falta = c.getBoundingClientRect().right - Math.max(...anchos);
        if (anchos.length > 1 && falta > 250) fallos.push(`cabecera sin dibujo con ${Math.round(falta)} px vacíos a la derecha (${t.className})`);
      }
    }
    // Título de bloque al lado de sus piezas
    for (const b of document.querySelectorAll('.bloque')) {
      const t = b.querySelector('.bloque-titulo'), p = b.querySelector('.bloque-piezas');
      if (t && p && vis(t) && t.getBoundingClientRect().right < p.getBoundingClientRect().left + 5 && p.getBoundingClientRect().height > t.getBoundingClientRect().height + 80)
        fallos.push(`columna vacía bajo el título «${t.textContent.trim()}»`);
    }
    return [...new Set(fallos)];
  }

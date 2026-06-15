(function () {
  const viewer = document.getElementById('pdfViewer');
  if (!viewer || typeof pdfjsLib === 'undefined') return;

  pdfjsLib.GlobalWorkerOptions.workerSrc = viewer.dataset.worker || '/static/js/pdf.worker.min.js';

  const url = viewer.dataset.url;
  const pagesEl = document.getElementById('pdfPages');
  const pagesInner = document.getElementById('pdfPagesInner') || pagesEl;
  const sidebarEl = document.getElementById('pdfSidebar');
  const loadingEl = document.getElementById('pdfLoading');
  const statusText = document.getElementById('pdfStatusText');
  const progressBar = document.getElementById('pdfProgressBar');
  const zoomLabel = document.getElementById('pdfZoomLabel');
  const zoomOutBtn = document.getElementById('pdfZoomOut');
  const zoomInBtn = document.getElementById('pdfZoomIn');
  const zoomFitBtn = document.getElementById('pdfZoomFit');
  const zoomResetBtn = document.getElementById('pdfZoomReset');

  const ZOOM_MIN = 0.5;
  const ZOOM_MAX = 3;
  const ZOOM_STEP = 0.25;

  const loadingTask = pdfjsLib.getDocument({
    url: url,
    rangeChunkSize: 65536,
    disableAutoFetch: false,
    disableStream: false,
  });

  let pdfDoc = null;
  let rendered = 0;
  let zoomFactor = 1;
  let baseRenderScale = Math.min(window.devicePixelRatio || 1, 2) * 1.3;
  const thumbItems = [];
  const pageWraps = {};
  const pageCanvases = {};
  let scrollObserver = null;
  let isJumping = false;
  let rerenderTimer = null;
  let resizeTimer = null;
  let autoFitDone = false;

  loadingTask.onProgress = function (data) {
    if (data.total > 0) {
      const pct = Math.round(data.loaded / data.total * 100);
      progressBar.style.width = pct + '%';
      statusText.textContent = '已下载 ' + pct + '%，准备渲染…';
    }
  };

  loadingTask.promise.then(function (pdf) {
    pdfDoc = pdf;
    loadingEl.remove();
    statusText.innerHTML = '共 <strong>' + pdf.numPages + '</strong> 页，已显示 <strong>0</strong> 页';
    initZoomControls();
    initScrollObserver();
    renderMainPage(1);
    if (pdf.numPages > 1) loadRemainingPages(2);
  }).catch(function (err) {
    loadingEl.innerHTML = '<span style="color:#ef4444">加载失败：' + err.message + '</span>';
    statusText.textContent = '加载失败';
  });

  function renderCanvas(page, scale) {
    const viewport = page.getViewport({ scale: scale });
    const canvas = document.createElement('canvas');
    const ctx = canvas.getContext('2d');
    canvas.width = viewport.width;
    canvas.height = viewport.height;
    return page.render({ canvasContext: ctx, viewport: viewport }).promise.then(function () {
      return { canvas: canvas, viewport: viewport, scale: scale };
    });
  }

  function setCanvasDisplay(canvas, viewport, renderScale) {
    const baseW = viewport.width / renderScale;
    const baseH = viewport.height / renderScale;
    canvas.dataset.baseW = baseW;
    canvas.dataset.baseH = baseH;
    canvas.dataset.renderScale = renderScale;
    canvas.style.width = (baseW * zoomFactor) + 'px';
    canvas.style.height = (baseH * zoomFactor) + 'px';
    canvas.style.maxWidth = 'none';
  }

  function renderMainPage(num) {
    const renderScale = baseRenderScale * (zoomFactor > 1 ? zoomFactor : 1);
    return pdfDoc.getPage(num).then(function (page) {
      return renderCanvas(page, renderScale).then(function (result) {
        const wrap = document.createElement('div');
        wrap.className = 'pdf-page-wrap';
        wrap.id = 'pdf-page-' + num;
        wrap.dataset.page = num;
        setCanvasDisplay(result.canvas, result.viewport, renderScale);
        wrap.appendChild(result.canvas);
        pagesInner.appendChild(wrap);
        pageWraps[num] = wrap;
        pageCanvases[num] = result.canvas;
        if (scrollObserver) scrollObserver.observe(wrap);

        pdfDoc.getPage(num).then(function (p) {
          return renderCanvas(p, 0.22);
        }).then(function (thumbResult) {
          const thumb = document.createElement('div');
          thumb.className = 'pdf-thumb';
          thumb.dataset.page = num;
          thumbResult.canvas.style.width = '100%';
          thumbResult.canvas.style.height = 'auto';
          thumb.appendChild(thumbResult.canvas);
          const label = document.createElement('div');
          label.className = 'pdf-thumb-num';
          label.textContent = num;
          thumb.appendChild(label);
          thumb.addEventListener('click', function (e) {
            e.preventDefault();
            goToPage(num);
          });
          sidebarEl.appendChild(thumb);
          thumbItems.push(thumb);
          if (num === 1) setActiveThumb(1);
        });

        rendered++;
        updateStatus();

        if (num === 1) {
          requestAnimationFrame(function () {
            fitToWidth();
            autoFitDone = true;
          });
        }
      });
    });
  }

  function rerenderPage(num) {
    const wrap = pageWraps[num];
    if (!wrap || !pdfDoc) return Promise.resolve();
    const renderScale = baseRenderScale * Math.max(1, zoomFactor);
    return pdfDoc.getPage(num).then(function (page) {
      return renderCanvas(page, renderScale);
    }).then(function (result) {
      const old = pageCanvases[num];
      setCanvasDisplay(result.canvas, result.viewport, renderScale);
      if (old && old.parentNode) old.parentNode.replaceChild(result.canvas, old);
      pageCanvases[num] = result.canvas;
    });
  }

  function scheduleRerenderVisible() {
    if (zoomFactor <= 1) {
      applyZoomDisplay();
      return;
    }
    clearTimeout(rerenderTimer);
    rerenderTimer = setTimeout(function () {
      const visible = getVisiblePageNums();
      let chain = Promise.resolve();
      visible.forEach(function (num) {
        chain = chain.then(function () { return rerenderPage(num); });
      });
    }, 350);
  }

  function getVisiblePageNums() {
    const nums = [];
    const rootRect = pagesEl.getBoundingClientRect();
    Object.keys(pageWraps).forEach(function (key) {
      const num = parseInt(key, 10);
      const rect = pageWraps[num].getBoundingClientRect();
      if (rect.bottom > rootRect.top && rect.top < rootRect.bottom) nums.push(num);
    });
    return nums.length ? nums : [1];
  }

  function applyZoomDisplay() {
    Object.keys(pageCanvases).forEach(function (key) {
      const canvas = pageCanvases[key];
      const baseW = parseFloat(canvas.dataset.baseW);
      const baseH = parseFloat(canvas.dataset.baseH);
      if (!baseW) return;
      canvas.style.width = (baseW * zoomFactor) + 'px';
      canvas.style.height = (baseH * zoomFactor) + 'px';
    });
    Object.keys(pageWraps).forEach(function (key) {
      pageWraps[key].classList.toggle('pdf-page-zoomed', zoomFactor !== 1);
    });
  }

  function updateZoomUI() {
    const pct = Math.round(zoomFactor * 100);
    if (zoomLabel) zoomLabel.textContent = pct + '%';
    if (zoomOutBtn) zoomOutBtn.disabled = zoomFactor <= ZOOM_MIN;
    if (zoomInBtn) zoomInBtn.disabled = zoomFactor >= ZOOM_MAX;
  }

  function setZoom(factor) {
    zoomFactor = Math.max(ZOOM_MIN, Math.min(ZOOM_MAX, Math.round(factor / ZOOM_STEP) * ZOOM_STEP));
    updateZoomUI();
    applyZoomDisplay();
    scheduleRerenderVisible();
  }

  function fitToWidth() {
    const canvas = pageCanvases[1];
    if (!canvas || !pagesEl) return;
    const baseW = parseFloat(canvas.dataset.baseW);
    if (!baseW) return;
    const padding = 40;
    const available = pagesEl.clientWidth - padding;
    if (available <= 0) return;
    setZoom(available / baseW);
  }

  function initZoomControls() {
    updateZoomUI();
    if (zoomOutBtn) zoomOutBtn.addEventListener('click', function () { setZoom(zoomFactor - ZOOM_STEP); });
    if (zoomInBtn) zoomInBtn.addEventListener('click', function () { setZoom(zoomFactor + ZOOM_STEP); });
    if (zoomFitBtn) zoomFitBtn.addEventListener('click', fitToWidth);
    if (zoomResetBtn) zoomResetBtn.addEventListener('click', function () { setZoom(1); });

    pagesEl.addEventListener('wheel', function (e) {
      if (!e.ctrlKey && !e.metaKey) return;
      e.preventDefault();
      setZoom(zoomFactor + (e.deltaY < 0 ? ZOOM_STEP : -ZOOM_STEP));
    }, { passive: false });

    window.addEventListener('resize', function () {
      if (!autoFitDone) return;
      clearTimeout(resizeTimer);
      resizeTimer = setTimeout(fitToWidth, 250);
    });

    document.addEventListener('keydown', function (e) {
      if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') return;
      if ((e.ctrlKey || e.metaKey) && (e.key === '=' || e.key === '+')) {
        e.preventDefault();
        setZoom(zoomFactor + ZOOM_STEP);
      } else if ((e.ctrlKey || e.metaKey) && e.key === '-') {
        e.preventDefault();
        setZoom(zoomFactor - ZOOM_STEP);
      } else if ((e.ctrlKey || e.metaKey) && e.key === '0') {
        e.preventDefault();
        setZoom(1);
      }
    });
  }

  function updateStatus() {
    if (rendered < pdfDoc.numPages) {
      statusText.innerHTML = '共 <strong>' + pdfDoc.numPages + '</strong> 页，已显示 <strong>' + rendered + '</strong> 页（其余加载中…）';
    } else {
      statusText.innerHTML = '共 <strong>' + pdfDoc.numPages + '</strong> 页，全部加载完成';
      progressBar.style.width = '100%';
    }
  }

  function loadRemainingPages(start) {
    let current = start;
    function next() {
      if (current > pdfDoc.numPages) return;
      renderMainPage(current).then(function () {
        current++;
        requestAnimationFrame(next);
      });
    }
    next();
  }

  function goToPage(num) {
    const wrap = pageWraps[num];
    if (!wrap || !pagesEl) return;

    isJumping = true;
    setActiveThumb(num);

    const delta = wrap.getBoundingClientRect().top - pagesEl.getBoundingClientRect().top;
    pagesEl.scrollBy({ top: delta - 16, behavior: 'smooth' });

    clearTimeout(goToPage._timer);
    goToPage._timer = setTimeout(function () { isJumping = false; }, 700);
  }

  function setActiveThumb(num) {
    thumbItems.forEach(function (t) {
      t.classList.toggle('active', parseInt(t.dataset.page, 10) === num);
    });
    if (!sidebarEl) return;
    const active = thumbItems.find(function (t) { return parseInt(t.dataset.page, 10) === num; });
    if (!active) return;
    const delta = active.getBoundingClientRect().top - sidebarEl.getBoundingClientRect().top;
    const half = sidebarEl.clientHeight / 2 - active.offsetHeight / 2;
    sidebarEl.scrollBy({ top: delta - half, behavior: 'smooth' });
  }

  function initScrollObserver() {
    if (!('IntersectionObserver' in window)) return;
    scrollObserver = new IntersectionObserver(function (entries) {
      if (isJumping) return;
      let best = null;
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          if (!best || entry.intersectionRatio > best.intersectionRatio) {
            best = entry;
          }
        }
      });
      if (best) setActiveThumb(parseInt(best.target.dataset.page, 10));
      if (zoomFactor > 1) scheduleRerenderVisible();
    }, { root: pagesEl, threshold: [0.25, 0.5, 0.75] });
  }
})();

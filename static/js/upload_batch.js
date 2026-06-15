document.addEventListener('DOMContentLoaded', () => {
  const form = document.getElementById('uploadForm');
  const uploadZone = document.getElementById('uploadZone');
  const fileInput = document.getElementById('fileInput');
  const uploadDrop = document.getElementById('uploadDrop');
  const uploadSelected = document.getElementById('uploadSelected');
  const uploadAddMore = document.getElementById('uploadAddMore');
  const pickBtn = document.getElementById('pickFileBtn');
  const addMoreBtn = document.getElementById('addMoreBtn');
  const clearBtn = document.getElementById('clearFileBtn');
  const fileList = document.getElementById('fileList');
  const fileCount = document.getElementById('fileCount');
  const totalSize = document.getElementById('totalSize');
  const uploadBtn = document.getElementById('uploadBtn');
  const progress = document.getElementById('uploadProgress');
  const progressBar = document.getElementById('uploadProgressBar');
  const progressText = document.getElementById('uploadProgressText');

  const icons = {
    pdf: '📄', png: '🖼️', jpg: '🖼️', jpeg: '🖼️', gif: '🖼️', webp: '🖼️',
    mp4: '🎬', mov: '🎬', zip: '🗃️', rar: '🗃️', mp3: '🎵', doc: '📝', docx: '📝',
    xls: '📊', xlsx: '📊', ppt: '📽️', pptx: '📽️',
  };

  let queue = [];
  let uploading = false;

  function formatSize(bytes) {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 ** 2) return (bytes / 1024).toFixed(1) + ' KB';
    if (bytes < 1024 ** 3) return (bytes / 1024 ** 2).toFixed(1) + ' MB';
    return (bytes / 1024 ** 3).toFixed(2) + ' GB';
  }

  function fileKey(file) {
    return file.name + '|' + file.size + '|' + file.lastModified;
  }

  function getIcon(name) {
    const ext = name.split('.').pop().toLowerCase();
    return icons[ext] || '📎';
  }

  function addFiles(fileListLike) {
    const incoming = Array.from(fileListLike);
    if (!incoming.length) return;

    const existing = new Set(queue.map(item => item.key));
    incoming.forEach(file => {
      const key = fileKey(file);
      if (!existing.has(key)) {
        queue.push({ file, key, status: 'pending', error: '' });
        existing.add(key);
      }
    });
    renderQueue();
  }

  function removeFile(key) {
    if (uploading) return;
    queue = queue.filter(item => item.key !== key);
    syncInputFiles();
    renderQueue();
  }

  function clearQueue() {
    if (uploading) return;
    queue = [];
    fileInput.value = '';
    uploadDrop.hidden = false;
    uploadSelected.hidden = true;
    progress.hidden = true;
    uploadBtn.disabled = false;
    addMoreBtn.disabled = false;
    if (uploadAddMore) uploadAddMore.classList.remove('is-disabled');
  }

  function syncInputFiles() {
    const dt = new DataTransfer();
    queue.forEach(item => dt.items.add(item.file));
    fileInput.files = dt.files;
  }

  function renderQueue() {
    if (!queue.length) {
      clearQueue();
      return;
    }

    fileCount.textContent = queue.length;
    totalSize.textContent = '共 ' + formatSize(queue.reduce((sum, item) => sum + item.file.size, 0));
    fileList.innerHTML = '';

    queue.forEach(item => {
      const li = document.createElement('li');
      li.className = 'upload-file-item';
      if (item.status === 'uploading') li.classList.add('is-uploading');
      if (item.status === 'done') li.classList.add('is-done');
      if (item.status === 'error') li.classList.add('is-error');

      const statusText = {
        pending: '',
        uploading: '上传中…',
        done: '✓ 完成',
        error: item.error || '失败',
      }[item.status];

      li.innerHTML =
        '<span class="upload-file-icon">' + getIcon(item.file.name) + '</span>' +
        '<div class="upload-file-meta">' +
          '<div class="upload-file-name">' + escapeHtml(item.file.name) + '</div>' +
          '<div class="upload-file-size">' + formatSize(item.file.size) +
            (statusText ? ' · <span class="upload-file-status">' + escapeHtml(statusText) + '</span>' : '') +
          '</div>' +
        '</div>' +
        (uploading || item.status === 'done'
          ? ''
          : '<button type="button" class="upload-file-remove" data-key="' + escapeAttr(item.key) + '" aria-label="移除">×</button>');

      fileList.appendChild(li);
    });

    fileList.querySelectorAll('.upload-file-remove').forEach(btn => {
      btn.addEventListener('click', () => removeFile(btn.dataset.key));
    });

    uploadDrop.hidden = true;
    uploadSelected.hidden = false;
    if (!uploading) {
      uploadBtn.textContent = queue.some(i => i.status === 'error') ? '重试失败项' : '开始上传';
    }
    syncInputFiles();
  }

  function escapeHtml(str) {
    return str.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  function escapeAttr(str) {
    return str.replace(/&/g, '&amp;').replace(/"/g, '&quot;');
  }

  function uploadOne(item, csrfToken) {
    return new Promise((resolve, reject) => {
      const formData = new FormData();
      formData.append('csrf_token', csrfToken);
      formData.append('file', item.file);

      const xhr = new XMLHttpRequest();
      xhr.upload.addEventListener('progress', ev => {
        if (!ev.lengthComputable) return;
        const filePct = ev.loaded / ev.total;
        const doneCount = queue.filter(i => i.status === 'done').length;
        const overall = ((doneCount + filePct) / queue.length) * 100;
        progressBar.style.width = Math.round(overall) + '%';
        progressText.textContent = '上传中 ' + (doneCount + 1) + '/' + queue.length + '：' + item.file.name;
      });

      xhr.addEventListener('load', () => {
        let data = {};
        try { data = JSON.parse(xhr.responseText); } catch (e) { /* ignore */ }
        if (xhr.status === 200 && data.success) {
          resolve(data);
        } else {
          reject(new Error(data.error || '上传失败'));
        }
      });

      xhr.addEventListener('error', () => reject(new Error('网络错误')));
      xhr.open('POST', form.action || window.location.pathname);
      xhr.setRequestHeader('X-Requested-With', 'XMLHttpRequest');
      xhr.setRequestHeader('X-CSRFToken', csrfToken);
      xhr.send(formData);
    });
  }

  async function startUpload() {
    if (!queue.length || uploading) return;

    const pending = queue.filter(item => item.status !== 'done');
    if (!pending.length) {
      window.location.href = '/?uploaded_count=' + queue.length;
      return;
    }

    uploading = true;
    progress.hidden = false;
    uploadBtn.disabled = true;
    clearBtn.disabled = true;
    addMoreBtn.disabled = true;
    if (uploadAddMore) uploadAddMore.classList.add('is-disabled');

    const csrfToken = form.querySelector('[name="csrf_token"]').value;
    let successCount = queue.filter(item => item.status === 'done').length;

    for (const item of queue) {
      if (item.status === 'done') continue;

      item.status = 'uploading';
      item.error = '';
      renderQueue();

      try {
        await uploadOne(item, csrfToken);
        item.status = 'done';
        successCount++;
      } catch (err) {
        item.status = 'error';
        item.error = err.message;
      }
      renderQueue();
    }

    uploading = false;
    uploadBtn.disabled = false;
    clearBtn.disabled = false;
    addMoreBtn.disabled = false;
    if (uploadAddMore) uploadAddMore.classList.remove('is-disabled');

    const failed = queue.filter(item => item.status === 'error');
    if (!failed.length) {
      progressBar.style.width = '100%';
      progressText.textContent = '全部上传完成，正在跳转…';
      window.location.href = '/?uploaded_count=' + successCount;
      return;
    }

    progressText.textContent = '完成 ' + successCount + ' 个，失败 ' + failed.length + ' 个';
    uploadBtn.textContent = '重试失败项';
  }

  function openFilePicker() {
    if (uploading) return;
    fileInput.click();
  }

  function handleDragOver(e) {
    if (uploading) return;
    e.preventDefault();
    if (uploadSelected.hidden) {
      uploadDrop?.classList.add('dragover');
    } else {
      uploadAddMore?.classList.add('dragover');
    }
  }

  function handleDragLeave(e) {
    e.preventDefault();
    if (!uploadZone?.contains(e.relatedTarget)) {
      uploadDrop?.classList.remove('dragover');
      uploadAddMore?.classList.remove('dragover');
    }
  }

  function handleDrop(e) {
    if (uploading) return;
    e.preventDefault();
    uploadDrop?.classList.remove('dragover');
    uploadAddMore?.classList.remove('dragover');
    if (e.dataTransfer?.files?.length) addFiles(e.dataTransfer.files);
  }

  pickBtn?.addEventListener('click', e => {
    e.stopPropagation();
    openFilePicker();
  });

  addMoreBtn?.addEventListener('click', openFilePicker);

  uploadDrop?.addEventListener('click', e => {
    if (e.target === pickBtn || uploading) return;
    openFilePicker();
  });

  uploadAddMore?.addEventListener('click', () => {
    if (!uploading) openFilePicker();
  });

  clearBtn?.addEventListener('click', clearQueue);

  fileInput?.addEventListener('change', () => {
    if (fileInput.files.length) addFiles(fileInput.files);
    fileInput.value = '';
    syncInputFiles();
  });

  uploadZone?.addEventListener('dragenter', handleDragOver);
  uploadZone?.addEventListener('dragover', handleDragOver);
  uploadZone?.addEventListener('dragleave', handleDragLeave);
  uploadZone?.addEventListener('drop', handleDrop);

  uploadBtn?.addEventListener('click', startUpload);

  form?.addEventListener('submit', e => {
    e.preventDefault();
    startUpload();
  });
});

document.addEventListener('DOMContentLoaded', () => {
  // 图片预览模态框
  const modal = document.getElementById('imageModal');
  const modalImg = document.getElementById('modalImage');
  const closeBtn = document.querySelector('.close');

  if (modal && modalImg) {
    document.querySelectorAll('.preview-link').forEach(link => {
      link.addEventListener('click', e => {
        e.preventDefault();
        modalImg.src = link.dataset.src;
        modal.style.display = 'block';
        document.body.style.overflow = 'hidden';
      });
    });

    const closeModal = () => {
      modal.style.display = 'none';
      document.body.style.overflow = '';
    };

    closeBtn?.addEventListener('click', closeModal);
    modal.addEventListener('click', e => { if (e.target === modal) closeModal(); });
    document.addEventListener('keydown', e => { if (e.key === 'Escape') closeModal(); });
  }

  // 分类页文件名筛选
  const filterInput = document.getElementById('fileFilter');
  const fileList = document.getElementById('fileList');
  const noResult = document.getElementById('noFilterResult');

  if (filterInput && fileList) {
    filterInput.addEventListener('input', () => {
      const q = filterInput.value.toLowerCase().trim();
      let visible = 0;
      fileList.querySelectorAll('.file-card').forEach(card => {
        const match = !q || card.dataset.name.includes(q);
        card.style.display = match ? '' : 'none';
        if (match) visible++;
      });
      if (noResult) noResult.hidden = visible > 0;
    });
  }

  // Toast 自动消失
  document.querySelectorAll('.toast').forEach(toast => {
    setTimeout(() => {
      toast.style.transition = 'opacity .4s';
      toast.style.opacity = '0';
      setTimeout(() => toast.remove(), 400);
    }, 4000);
  });
});

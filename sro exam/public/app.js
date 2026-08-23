document.addEventListener('DOMContentLoaded', () => {
  const dropZone = document.getElementById('drop-zone');
  const fileInput = document.getElementById('file-input');
  const samplesContainer = document.getElementById('samples-container');
  const loadingOverlay = document.getElementById('loading');
  const loadingText = document.getElementById('loading-text');
  const resultsArea = document.getElementById('results-area');

  // Result Elements
  const examTitle = document.getElementById('exam-title');
  const examInstructions = document.getElementById('exam-instructions');
  const badgeQuestions = document.getElementById('badge-questions');
  const badgeImages = document.getElementById('badge-images');
  const badgeFilename = document.getElementById('badge-filename');
  const questionsList = document.getElementById('questions-list');
  const jsonCode = document.getElementById('json-code');
  const htmlContainer = document.getElementById('html-container');
  const btnDownload = document.getElementById('btn-download');
  const btnCopyJson = document.getElementById('btn-copy-json');

  let currentExamJSON = null;
  let currentFilename = '';

  // Load Workspace Samples on init
  loadSamples();

  // Drag & Drop Event Listeners
  dropZone.addEventListener('click', () => fileInput.click());
  
  dropZone.addEventListener('dragover', (e) => {
    e.preventDefault();
    dropZone.classList.add('drag-over');
  });

  dropZone.addEventListener('dragleave', () => {
    dropZone.classList.remove('drag-over');
  });

  dropZone.addEventListener('drop', (e) => {
    e.preventDefault();
    dropZone.classList.remove('drag-over');
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      const file = e.dataTransfer.files[0];
      if (file.name.endsWith('.docx')) {
        uploadFile(file);
      } else {
        alert('กรุณาเลือกไฟล์ .docx เท่านั้น');
      }
    }
  });

  fileInput.addEventListener('change', (e) => {
    if (fileInput.files && fileInput.files.length > 0) {
      uploadFile(fileInput.files[0]);
    }
  });

  // Tab Switching
  document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
      document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));

      btn.classList.add('active');
      const targetTab = btn.getAttribute('data-tab');
      document.getElementById(targetTab).classList.add('active');
    });
  });

  // Copy JSON Button
  btnCopyJson.addEventListener('click', () => {
    if (currentExamJSON) {
      navigator.clipboard.writeText(JSON.stringify(currentExamJSON, null, 2));
      btnCopyJson.textContent = '✅ คัดลอกสำเร็จ!';
      setTimeout(() => {
        btnCopyJson.textContent = '📋 คัดลอก JSON';
      }, 2000);
    }
  });

  // Download Cleaned Docx Button
  btnDownload.addEventListener('click', async () => {
    if (!currentExamJSON) return;

    try {
      showLoading('กำลังเรนเดอร์และสร้างไฟล์ .docx ที่จัดฟอร์แมตสะอาด...');
      const response = await fetch('/api/render', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ examJSON: currentExamJSON })
      });

      if (!response.ok) {
        throw new Error('ไม่สามารถสร้างไฟล์ .docx ได้');
      }

      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `cleaned_${currentFilename || 'exam'}`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      alert('เกิดข้อผิดพลาดในการดาวน์โหลด: ' + err.message);
    } finally {
      hideLoading();
    }
  });

  /**
   * Fetch sample docx files from workspace
   */
  async function loadSamples() {
    try {
      const res = await fetch('/api/samples');
      const data = await res.json();
      if (data.success && data.samples.length > 0) {
        samplesContainer.innerHTML = '';
        data.samples.forEach(sampleName => {
          const chip = document.createElement('button');
          chip.className = 'sample-chip';
          chip.innerHTML = `📄 ${sampleName}`;
          chip.addEventListener('click', () => parseSample(sampleName));
          samplesContainer.appendChild(chip);
        });
      } else {
        samplesContainer.innerHTML = '<span style="color: var(--text-muted);">ไม่พบไฟล์ตัวอย่าง</span>';
      }
    } catch (err) {
      console.error('Error loading samples:', err);
    }
  }

  /**
   * Parse a workspace sample file
   */
  async function parseSample(filename) {
    showLoading(`กำลังอ่านและสกัดข้อสอบจาก ${filename}...`);
    try {
      const res = await fetch('/api/parse-sample', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ filename })
      });
      const data = await res.json();
      if (!data.success) {
        throw new Error(data.error);
      }
      renderResults(data);
    } catch (err) {
      alert('เกิดข้อผิดพลาดในการประมวลผล: ' + err.message);
    } finally {
      hideLoading();
    }
  }

  /**
   * Upload and parse user selected .docx file
   */
  async function uploadFile(file) {
    showLoading(`กำลังอัปโหลดและสกัดข้อสอบจาก ${file.name}...`);
    const formData = new FormData();
    formData.append('file', file);

    try {
      const res = await fetch('/api/upload', {
        method: 'POST',
        body: formData
      });
      const data = await res.json();
      if (!data.success) {
        throw new Error(data.error);
      }
      renderResults(data);
    } catch (err) {
      alert('เกิดข้อผิดพลาดในการอัปโหลด: ' + err.message);
    } finally {
      hideLoading();
    }
  }

  /**
   * Render extracted results to UI
   */
  function renderResults(data) {
    const { examJSON, rawHtml, filename } = data;
    currentExamJSON = examJSON;
    currentFilename = filename;

    // Set Meta Header
    examTitle.textContent = examJSON.title || 'ชุดข้อสอบ';
    examInstructions.textContent = examJSON.instructions || '';
    
    // Count stats
    const totalQ = examJSON.questions ? examJSON.questions.length : 0;
    const imgCount = examJSON.questions ? examJSON.questions.filter(q => q.has_image).length : 0;
    const partsCount = examJSON.parts ? examJSON.parts.length : 0;

    badgeQuestions.textContent = `${totalQ} ข้อสอบ (${partsCount} ตอน/Part)`;
    badgeImages.textContent = `${imgCount} รูปภาพ`;
    badgeFilename.textContent = filename;

    // Render Questions by Part if parts are available
    questionsList.innerHTML = '';

    const renderCard = (q) => {
      const card = document.createElement('div');
      card.className = 'question-card';
      const displayNo = q.part_q_no || q.no;

      let html = `
        <div class="question-header">
          <span class="question-no">${displayNo}.</span> ${escapeHtml(q.question)}
          <span style="float: right; font-size: 0.75rem; color: var(--text-muted); background: rgba(255,255,255,0.05); padding: 2px 8px; border-radius: 4px;">ข้อรวม #${q.no}</span>
        </div>
      `;

      const imgList = (q.images && q.images.length > 0) ? q.images : (q.image_base64 ? [q.image_base64] : []);
      if (imgList.length > 0) {
        html += `<div class="question-image-wrapper" style="display: flex; gap: 10px; justify-content: center; flex-wrap: wrap;">`;
        imgList.forEach(imgBase64 => {
          html += `<img src="${imgBase64}" class="question-img" alt="Question Image" style="max-height: 180px;" />`;
        });
        html += `</div>`;
      }

      if (q.options && q.options.length > 0) {
        html += `<div class="options-grid">`;
        q.options.forEach(opt => {
          html += `<div class="option-item">${escapeHtml(opt)}</div>`;
        });
        html += `</div>`;
      }

      card.innerHTML = html;
      return card;
    };

    if (examJSON.parts && examJSON.parts.length > 0) {
      examJSON.parts.forEach(part => {
        const partSection = document.createElement('div');
        partSection.className = 'part-section';

        const partHeader = document.createElement('div');
        partHeader.className = 'part-header';
        const partTitleText = part.instructions 
          ? `${part.part_title} : ${part.instructions}`
          : part.part_title;
        partHeader.innerHTML = `📌 <span class="part-title">${escapeHtml(partTitleText)}</span>`;
        partSection.appendChild(partHeader);

        if (part.passage_or_context) {
          const contextBox = document.createElement('div');
          contextBox.className = 'passage-context-box';
          contextBox.innerHTML = `📖 <strong>บริบท / บทอ่านประกอบ:</strong><br><pre>${escapeHtml(part.passage_or_context)}</pre>`;
          partSection.appendChild(contextBox);
        }

        if (part.context_table && part.context_table.length > 0) {
          const tableBox = document.createElement('div');
          tableBox.className = 'table-context-box';
          let tableHtml = `<div class="table-title">📊 <strong>ตารางข้อมูลประกอบ:</strong></div><table class="rendered-context-table">`;
          part.context_table.forEach((row, rIdx) => {
            const isHeader = rIdx === 0;
            const tag = isHeader ? 'th' : 'td';
            tableHtml += `<tr>`;
            row.forEach(cell => {
              tableHtml += `<${tag}>${escapeHtml(cell)}</${tag}>`;
            });
            tableHtml += `</tr>`;
          });
          tableHtml += `</table>`;
          tableBox.innerHTML = tableHtml;
          partSection.appendChild(tableBox);
        }

        const isImageGridPart = part.questions.length > 1 && part.questions.every(q => q.has_image && q.options.length === 0 && (q.question.includes('[รูปภาพประกอบข้อสอบ]') || q.question.trim() === ''));

        if (isImageGridPart) {
          const gridContainer = document.createElement('div');
          gridContainer.className = 'image-grid-container';
          
          part.questions.forEach(q => {
            const gridCard = document.createElement('div');
            gridCard.className = 'image-grid-card';
            const imgSrc = q.images && q.images.length > 0 ? q.images[0] : q.image_base64;
            gridCard.innerHTML = `
              <div class="image-grid-header">
                <span class="image-grid-no">${q.part_q_no}.</span>
                <span class="image-grid-global-no">ข้อรวม #${q.no}</span>
              </div>
              <div class="image-grid-img-wrapper">
                <img src="${imgSrc}" class="image-grid-img" alt="Flashcard Image" />
              </div>
              <div class="image-grid-blank">[ &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; ]</div>
            `;
            gridContainer.appendChild(gridCard);
          });

          partSection.appendChild(gridContainer);
        } else {
          const partQuestionsList = document.createElement('div');
          partQuestionsList.className = 'part-questions-list';
          part.questions.forEach(q => {
            partQuestionsList.appendChild(renderCard(q));
          });
          partSection.appendChild(partQuestionsList);
        }

        questionsList.appendChild(partSection);
      });
    } else if (examJSON.questions && examJSON.questions.length > 0) {
      examJSON.questions.forEach(q => {
        questionsList.appendChild(renderCard(q));
      });
    } else {
      questionsList.innerHTML = '<p style="color: var(--text-muted); text-align: center;">ไม่พบข้อสอบในไฟล์นี้</p>';
    }

    // Render JSON & Raw HTML
    jsonCode.textContent = JSON.stringify(examJSON, null, 2);
    htmlContainer.innerHTML = rawHtml || '<p>No HTML output</p>';

    // Show Results Area
    resultsArea.classList.remove('hidden');
    resultsArea.scrollIntoView({ behavior: 'smooth' });
  }

  function showLoading(text) {
    loadingText.textContent = text;
    loadingOverlay.classList.remove('hidden');
    resultsArea.classList.add('hidden');
  }

  function hideLoading() {
    loadingOverlay.classList.add('hidden');
  }

  function escapeHtml(text) {
    if (!text) return '';
    return text
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
  }
});

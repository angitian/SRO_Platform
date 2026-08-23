import express from 'express';
import multer from 'multer';
import path from 'path';
import fs from 'fs';
import { fileURLToPath } from 'url';
import { extractDocx, parseToExamJSON, renderToDocx, ExamJSON } from './docx_exam_poc.js';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const app = express();
const PORT = process.env.PORT || 3000;

// Setup upload storage directory
const uploadDir = path.join(__dirname, 'uploads');
if (!fs.existsSync(uploadDir)) {
  fs.mkdirSync(uploadDir, { recursive: true });
}

const upload = multer({ dest: uploadDir });

app.use(express.json({ limit: '50mb' }));
app.use(express.static(path.join(__dirname, 'public')));

/**
 * GET /api/samples - List available sample docx files in current directory
 */
app.get('/api/samples', (req, res) => {
  try {
    const files = fs.readdirSync(__dirname);
    const docxFiles = files.filter(f => f.endsWith('.docx') && !f.startsWith('~$') && !f.includes('cleaned'));
    res.json({ success: true, samples: docxFiles });
  } catch (err: any) {
    res.status(500).json({ success: false, error: err.message });
  }
});

/**
 * POST /api/parse-sample - Parse a workspace sample docx file
 */
app.post('/api/parse-sample', async (req, res) => {
  try {
    const { filename } = req.body;
    if (!filename) {
      return res.status(400).json({ success: false, error: 'Filename is required' });
    }

    const filePath = path.join(__dirname, filename);
    if (!fs.existsSync(filePath)) {
      return res.status(404).json({ success: false, error: 'Sample file not found' });
    }

    const { rawHtml, rawText } = await extractDocx(filePath);
    const examJSON = parseToExamJSON(rawHtml);

    res.json({
      success: true,
      filename,
      examJSON,
      rawHtml,
      rawText
    });
  } catch (err: any) {
    console.error('Error parsing sample:', err);
    res.status(500).json({ success: false, error: err.message });
  }
});

/**
 * POST /api/upload - Upload and parse a .docx file
 */
app.post('/api/upload', upload.single('file'), async (req, res) => {
  try {
    if (!req.file) {
      return res.status(400).json({ success: false, error: 'No file uploaded' });
    }

    const tempPath = req.file.path;
    const { rawHtml, rawText } = await extractDocx(tempPath);
    const examJSON = parseToExamJSON(rawHtml);

    // Clean up uploaded temp file
    fs.unlinkSync(tempPath);

    res.json({
      success: true,
      filename: req.file.originalname,
      examJSON,
      rawHtml,
      rawText
    });
  } catch (err: any) {
    console.error('Error parsing uploaded file:', err);
    if (req.file && fs.existsSync(req.file.path)) {
      fs.unlinkSync(req.file.path);
    }
    res.status(500).json({ success: false, error: err.message });
  }
});

/**
 * POST /api/render - Generate clean .docx from ExamJSON and send file back
 */
app.post('/api/render', async (req, res) => {
  const tempOutputFile = path.join(uploadDir, `cleaned_${Date.now()}.docx`);
  try {
    const { examJSON } = req.body;
    if (!examJSON || !examJSON.questions) {
      return res.status(400).json({ success: false, error: 'Invalid Exam JSON structure' });
    }

    await renderToDocx(examJSON as ExamJSON, tempOutputFile);

    res.download(tempOutputFile, 'output_cleaned.docx', (err) => {
      if (fs.existsSync(tempOutputFile)) {
        fs.unlinkSync(tempOutputFile);
      }
      if (err) {
        console.error('Error sending file download:', err);
      }
    });
  } catch (err: any) {
    console.error('Error rendering docx:', err);
    if (fs.existsSync(tempOutputFile)) {
      fs.unlinkSync(tempOutputFile);
    }
    res.status(500).json({ success: false, error: err.message });
  }
});

app.listen(PORT, () => {
  console.log(`=================================================`);
  console.log(`Docx Exam Parser Web App running on http://localhost:${PORT}`);
  console.log(`=================================================`);
});

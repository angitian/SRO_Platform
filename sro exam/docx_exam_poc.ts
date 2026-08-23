import fs from 'fs';
import path from 'path';
import mammoth from 'mammoth';
import * as cheerio from 'cheerio';
import {
  Document,
  Packer,
  Paragraph,
  TextRun,
  Table,
  TableRow,
  TableCell,
  BorderStyle,
  WidthType,
  AlignmentType,
  ImageRun
} from 'docx';

export interface ExamQuestion {
  no: number;          // Global continuous question number across entire exam
  part_q_no: number;   // Question number relative to current Part
  question: string;
  has_image: boolean;
  image_base64: string | null;
  images: string[];
  options: string[];
}

export interface ExamPart {
  part_no: number;
  part_title: string;
  instructions: string;
  passage_or_context: string | null;
  context_table: string[][] | null;
  questions: ExamQuestion[];
}

export interface ExamJSON {
  title: string;
  instructions: string;
  parts: ExamPart[];
  questions: ExamQuestion[];
}

/**
 * 1. extractDocx: Reads .docx file, converts to HTML with embedded base64 images, and raw text.
 */
export async function extractDocx(filePath: string): Promise<{ rawHtml: string; rawText: string }> {
  if (!fs.existsSync(filePath)) {
    throw new Error(`File not found: ${filePath}`);
  }

  const options = {
    convertImage: mammoth.images.imgElement((image) => {
      return image.read("base64").then((imageBuffer) => {
        return {
          src: `data:${image.contentType};base64,${imageBuffer}`
        };
      });
    })
  };

  const htmlResult = await mammoth.convertToHtml({ path: filePath }, options);
  const textResult = await mammoth.extractRawText({ path: filePath });

  return {
    rawHtml: htmlResult.value,
    rawText: textResult.value
  };
}

/**
 * Helper to split inline text containing multiple option prefixes (e.g. "a. option 1 b. option 2")
 */
function splitInlineOptions(text: string): string[] {
  const optionPattern = /(?:^|\s+|\t+)(\(?([a-dA-Dก-ง1-4])[\.\)\:]\s*)/g;
  const matches: { index: number; prefix: string }[] = [];
  let m: RegExpExecArray | null;

  while ((m = optionPattern.exec(text)) !== null) {
    const prefix = m[1];
    if (!prefix) continue;
    const idx = m.index + (m[0].length - prefix.length);
    matches.push({ index: idx, prefix: prefix.trim() });
  }

  if (matches.length <= 1) {
    return [text.trim()];
  }

  const result: string[] = [];
  const leadingText = text.substring(0, matches[0].index).trim();
  if (leadingText) {
    result.push(leadingText);
  }

  for (let i = 0; i < matches.length; i++) {
    const start = matches[i].index;
    const end = (i + 1 < matches.length) ? matches[i + 1].index : text.length;
    const optText = text.substring(start, end).trim();
    if (optText) {
      result.push(optText);
    }
  }

  return result;
}

/**
 * 2. parseToExamJSON: Converts raw HTML structure into structured Exam JSON with Parts, Images & Table Matrix.
 */
export function parseToExamJSON(rawHtml: string): ExamJSON {
  const $ = cheerio.load(rawHtml);
  
  let title = "ชุดข้อสอบ";
  let instructions = "คำชี้แจง: จงเลือกคำตอบที่ถูกต้องที่สุดเพียงข้อเดียว";
  const parts: ExamPart[] = [];
  const allQuestions: ExamQuestion[] = [];

  const partRegex = /^\s*(?:Part\s*\d+|ตอนที่\s*\d+)/i;
  const questionNumRegex = /^(?:ข้อ\s*|Question\s*)?(\d+)[\.\)\:]\s*(.*)/i;
  const letterPrefixRegex = /^\(?([a-z1-9ก-งA-Z])[\.\)\:]\s*(.*)/i;
  const fillInBlankRegex = /…|\.{3,}|_{3,}|\u2026/;
  const onlyDotsRegex = /^[\s\.\…\_\-\u2026]+$/;

  let currentPart: ExamPart | null = null;
  let currentQuestion: ExamQuestion | null = null;
  let isHeaderPhase = true;
  const headerTexts: string[] = [];
  let globalQNum = 1;
  let partQNum = 1;

  const blocks: { el: cheerio.Element; tagName: string }[] = [];
  
  $('body').find('p, table, li, img, h1, h2, h3, h4').each((_, el) => {
    // Skip elements inside tables (handled by table handler)
    if ($(el).parents('table').length > 0) {
      return;
    }
    // Skip standalone img element if it is inside p or li (we unpack img inside parent p below)
    if (el.name === 'img' && $(el).parents('p, li').length > 0) {
      return;
    }
    // If element is a paragraph containing images and no text, unpack each img element
    if (el.name === 'p' && $(el).find('img').length > 0) {
      const textOnly = $(el).clone().find('img').remove().end().text().trim();
      if (!textOnly) {
        $(el).find('img').each((_, imgEl) => {
          blocks.push({ el: imgEl, tagName: 'img' });
        });
        return;
      }
    }
    blocks.push({ el, tagName: el.name });
  });

  const ensureCurrentPart = (partTitle = "Part 1", instr = ""): ExamPart => {
    if (!currentPart) {
      currentPart = {
        part_no: parts.length + 1,
        part_title: partTitle,
        instructions: instr,
        passage_or_context: null,
        context_table: null,
        questions: []
      };
      partQNum = 1;
    }
    return currentPart;
  };

  const pushCurrentQuestion = () => {
    if (currentQuestion && currentPart) {
      currentPart.questions.push(currentQuestion);
      allQuestions.push(currentQuestion);
      currentQuestion = null;
    }
  };

  const pushCurrentPart = () => {
    pushCurrentQuestion();
    if (currentPart) {
      if (currentPart.questions.length > 0 || currentPart.passage_or_context || currentPart.context_table) {
        parts.push(currentPart);
      }
      currentPart = null;
    }
  };

  blocks.forEach(({ el, tagName }) => {
    const $el = $(el);
    const text = $el.text().trim();
    
    // Handle Table
    if (tagName === 'table') {
      isHeaderPhase = false;
      ensureCurrentPart();
      const tableData: string[][] = [];
      $el.find('tr').each((_, trEl) => {
        const rowData: string[] = [];
        $(trEl).find('td, th').each((_, tdEl) => {
          rowData.push($(tdEl).text().trim());
        });
        if (rowData.length > 0) {
          tableData.push(rowData);
        }
      });

      if (tableData.length > 0) {
        currentPart!.context_table = tableData;
      }
      return;
    }

    // Image check
    let base64Data: string | null = null;
    if (tagName === 'img') {
      const src = $el.attr('src') || '';
      if (src.startsWith('data:image')) {
        base64Data = src;
      }
    } else {
      const imgEl = $el.find('img');
      if (imgEl.length > 0) {
        const src = imgEl.attr('src') || '';
        if (src.startsWith('data:image')) {
          base64Data = src;
        }
      }
    }

    // Handle Header Phase text and logo images
    if (isHeaderPhase) {
      if (partRegex.test(text) || questionNumRegex.test(text)) {
        isHeaderPhase = false;
        if (headerTexts.length > 0 && title === "ชุดข้อสอบ") {
          title = headerTexts[0];
          if (headerTexts.length > 1) {
            instructions = headerTexts.slice(1).join(' ');
          }
        }
      } else {
        if (base64Data && !text) {
          // Top logo image before any header text - skip turning into question
          if (headerTexts.length === 0) {
            return;
          }
        } else if (text) {
          headerTexts.push(text);
          return;
        }
      }
    }

    // Handle Image in block
    if (base64Data && !text) {
      ensureCurrentPart();

      // If currentQuestion exists and doesn't have options yet, collect image for currentQuestion!
      if (currentQuestion) {
        if (!currentQuestion.images) {
          currentQuestion.images = [];
        }
        if (!currentQuestion.images.includes(base64Data)) {
          currentQuestion.images.push(base64Data);
        }
        currentQuestion.has_image = true;
        currentQuestion.image_base64 = currentQuestion.images[0];
        return;
      }

      // Otherwise create standalone image question
      pushCurrentQuestion();
      currentQuestion = {
        no: globalQNum++,
        part_q_no: partQNum++,
        question: `[รูปภาพประกอบข้อสอบ]`,
        has_image: true,
        image_base64: base64Data,
        images: [base64Data],
        options: []
      };
      pushCurrentQuestion();
      return;
    }

    if (!text && !base64Data) return;

    // Check Part / Section Header
    if (partRegex.test(text)) {
      isHeaderPhase = false;

      let pTitle = text;
      let pInstr = "";
      const colonIdx = text.indexOf(':');
      if (colonIdx !== -1) {
        pTitle = text.substring(0, colonIdx).trim();
        pInstr = text.substring(colonIdx + 1).trim();
      }

      const partNoMatch = pTitle.match(/Part\s*(\d+)|ตอนที่\s*(\d+)/i);
      const parsedPartNo = partNoMatch ? parseInt(partNoMatch[1] || partNoMatch[2], 10) : parts.length + 1;

      // If currentPart exists but has no questions and no context yet, update it instead of pushing empty part
      if (currentPart && currentPart.questions.length === 0 && !currentPart.passage_or_context && !currentPart.context_table) {
        currentPart.part_no = parsedPartNo;
        currentPart.part_title = pTitle;
        currentPart.instructions = pInstr;
      } else {
        pushCurrentPart();
        currentPart = {
          part_no: parsedPartNo,
          part_title: pTitle,
          instructions: pInstr,
          passage_or_context: null,
          context_table: null,
          questions: []
        };
      }
      partQNum = 1;
      return;
    }

    // Standalone dots line - append to current question
    if (onlyDotsRegex.test(text)) {
      if (currentQuestion) {
        currentQuestion.question += ' ' + text;
      }
      return;
    }

    const qMatch = text.match(questionNumRegex);
    const lMatch = text.match(letterPrefixRegex);
    const isFillInBlank = fillInBlankRegex.test(text) || text.includes('?');

    // Case 1: Line starts with a question number e.g. "1. expensive / Hot..."
    if (qMatch) {
      isHeaderPhase = false;
      pushCurrentQuestion();
      ensureCurrentPart();

      const parsedQNum = parseInt(qMatch[1], 10);
      let qText = qMatch[2] ? qMatch[2].trim() : text;
      const partsArr = splitInlineOptions(qText);
      let extractedOpts: string[] = [];

      if (partsArr.length > 1 && letterPrefixRegex.test(partsArr[1]) && !isFillInBlank) {
        qText = partsArr[0];
        extractedOpts = partsArr.slice(1);
      }

      const currentQNo = !isNaN(parsedQNum) ? parsedQNum : partQNum;
      partQNum = currentQNo + 1;

      currentQuestion = {
        no: globalQNum++,
        part_q_no: currentQNo,
        question: qText,
        has_image: !!base64Data,
        image_base64: base64Data,
        images: base64Data ? [base64Data] : [],
        options: extractedOpts
      };
      return;
    }

    // Case 2: Line starts with letter prefix or <LI>
    if (lMatch || tagName === 'li') {
      isHeaderPhase = false;
      ensureCurrentPart();

      // If line is fill-in blank question (e.g. "How long is a zebra? ……………") or has a question mark or no current question
      if ((isFillInBlank && !currentQuestion?.question.includes('Which sentence')) || !currentQuestion) {
        pushCurrentQuestion();
        currentQuestion = {
          no: globalQNum++,
          part_q_no: partQNum++,
          question: text,
          has_image: !!base64Data,
          image_base64: base64Data,
          images: base64Data ? [base64Data] : [],
          options: []
        };
        return;
      }

      // Otherwise, it's a multiple choice option for currentQuestion
      const partsArr = splitInlineOptions(text);
      partsArr.forEach(part => {
        if (letterPrefixRegex.test(part) || tagName === 'li') {
          currentQuestion!.options.push(part);
        } else if (!currentQuestion!.question.includes(part)) {
          currentQuestion!.question += ' ' + part;
        }
      });
      if (base64Data && !currentQuestion.has_image) {
        currentQuestion.has_image = true;
        currentQuestion.image_base64 = base64Data;
        if (!currentQuestion.images.includes(base64Data)) {
          currentQuestion.images.push(base64Data);
        }
      }
      return;
    }

    // Header Phase
    if (isHeaderPhase) {
      if (text) {
        headerTexts.push(text);
      }
    } else if (currentQuestion) {
      if (base64Data && !currentQuestion.has_image) {
        currentQuestion.has_image = true;
        currentQuestion.image_base64 = base64Data;
        if (!currentQuestion.images.includes(base64Data)) {
          currentQuestion.images.push(base64Data);
        }
      } else if (text) {
        if (isFillInBlank && !currentQuestion.question.includes(text)) {
          if (currentQuestion.options.length > 0 || currentQuestion.question.length > 80) {
            pushCurrentQuestion();
            currentQuestion = {
              no: globalQNum++,
              part_q_no: partQNum++,
              question: text,
              has_image: !!base64Data,
              image_base64: base64Data,
              images: base64Data ? [base64Data] : [],
              options: []
            };
          } else {
            currentQuestion.question += ' ' + text;
          }
        } else {
          currentQuestion.question += ' ' + text;
        }
      }
    } else {
      // Between section header and first question (e.g. passage text or table text)
      ensureCurrentPart();
      if (text) {
        currentPart!.passage_or_context = (currentPart!.passage_or_context ? currentPart!.passage_or_context + '\n' : '') + text;
      }
    }
  });

  pushCurrentPart();

  if (headerTexts.length > 0 && title === "ชุดข้อสอบ") {
    title = headerTexts[0];
    if (headerTexts.length > 1) {
      instructions = headerTexts.slice(1).join(' ');
    }
  }

  return {
    title,
    instructions,
    parts,
    questions: allQuestions
  };
}

/**
 * Helper to convert Base64 string to Buffer
 */
function base64ToBuffer(base64Data: string): Buffer {
  const cleanBase64 = base64Data.replace(/^data:image\/\w+;base64,/, '');
  return Buffer.from(cleanBase64, 'base64');
}

/**
 * 3. renderToDocx: Renders Exam JSON into a clean, well-formatted .docx file.
 */
export async function renderToDocx(examData: ExamJSON, outputPath: string): Promise<void> {
  const children: any[] = [];

  // Title
  children.push(
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { after: 200, before: 100 },
      children: [
        new TextRun({
          text: examData.title,
          bold: true,
          size: 32, // 16pt
          font: "TH Sarabun PSK"
        })
      ]
    })
  );

  // Instructions
  if (examData.instructions) {
    children.push(
      new Paragraph({
        alignment: AlignmentType.LEFT,
        spacing: { after: 300 },
        children: [
          new TextRun({
            text: examData.instructions,
            italic: true,
            size: 24, // 12pt
            font: "TH Sarabun PSK"
          })
        ]
      })
    );
  }

  // Helper function to render a single question
  const renderSingleQuestion = (q: ExamQuestion) => {
    const displayNo = q.part_q_no || q.no;
    children.push(
      new Paragraph({
        spacing: { before: 200, after: 100 },
        children: [
          new TextRun({
            text: `${displayNo}. `,
            bold: true,
            size: 26, // 13pt
            font: "TH Sarabun PSK"
          }),
          new TextRun({
            text: q.question,
            size: 26,
            font: "TH Sarabun PSK"
          })
        ]
      })
    );

    // Images if present
    const imgList = (q.images && q.images.length > 0) ? q.images : (q.image_base64 ? [q.image_base64] : []);
    if (imgList.length > 0) {
      imgList.forEach((imgBase64, imgIdx) => {
        try {
          const imgBuffer = base64ToBuffer(imgBase64);
          children.push(
            new Paragraph({
              alignment: AlignmentType.CENTER,
              spacing: { before: 100, after: 100 },
              children: [
                new ImageRun({
                  data: imgBuffer,
                  transformation: {
                    width: 250,
                    height: 180
                  }
                })
              ]
            })
          );
        } catch (err) {
          console.warn(`Could not render image #${imgIdx+1} for Question ${q.no}:`, err);
        }
      });
    }

    // Options in 2-Column Table (Borderless)
    if (q.options && q.options.length > 0) {
      const tableRows: TableRow[] = [];
      const opts = q.options;

      for (let i = 0; i < opts.length; i += 2) {
        const cell1Text = opts[i] || "";
        const cell2Text = opts[i + 1] || "";

        const createBorderlessCell = (text: string) =>
          new TableCell({
            width: { size: 4500, type: WidthType.DXA },
            borders: {
              top: { style: BorderStyle.NONE, size: 0, color: "auto" },
              bottom: { style: BorderStyle.NONE, size: 0, color: "auto" },
              left: { style: BorderStyle.NONE, size: 0, color: "auto" },
              right: { style: BorderStyle.NONE, size: 0, color: "auto" }
            },
            children: [
              new Paragraph({
                spacing: { before: 50, after: 50 },
                children: [
                  new TextRun({
                    text,
                    size: 24, // 12pt
                    font: "TH Sarabun PSK"
                  })
                ]
              })
            ]
          });

        tableRows.push(
          new TableRow({
            children: [
              createBorderlessCell(cell1Text),
              createBorderlessCell(cell2Text)
            ]
          })
        );
      }

      const optionsTable = new Table({
        width: { size: 9000, type: WidthType.DXA },
        rows: tableRows
      });

      children.push(optionsTable);
    }

    children.push(
      new Paragraph({
        spacing: { after: 150 },
        children: []
      })
    );
  };

  // Render Parts if available
  if (examData.parts && examData.parts.length > 0) {
    for (const part of examData.parts) {
      // Part Header
      const headerText = part.instructions 
        ? `${part.part_title} : ${part.instructions}`
        : part.part_title;

      children.push(
        new Paragraph({
          spacing: { before: 300, after: 150 },
          children: [
            new TextRun({
              text: headerText,
              bold: true,
              size: 28, // 14pt
              font: "TH Sarabun PSK"
            })
          ]
        })
      );

      // Context / Passage text if present
      if (part.passage_or_context) {
        const lines = part.passage_or_context.split('\n');
        for (const line of lines) {
          children.push(
            new Paragraph({
              spacing: { before: 50, after: 50 },
              children: [
                new TextRun({
                  text: line,
                  italic: true,
                  size: 24, // 12pt
                  font: "TH Sarabun PSK"
                })
              ]
            })
          );
        }
      }

      // Context Table Matrix if present (Render MS Word Table)
      if (part.context_table && part.context_table.length > 0) {
        const tableRows: TableRow[] = [];

        part.context_table.forEach((row, rowIndex) => {
          const isHeader = rowIndex === 0;
          const cells: TableCell[] = row.map((cellText) => {
            return new TableCell({
              shading: isHeader ? { fill: "F1F5F9" } : undefined,
              children: [
                new Paragraph({
                  spacing: { before: 80, after: 80 },
                  alignment: isHeader ? AlignmentType.CENTER : AlignmentType.LEFT,
                  children: [
                    new TextRun({
                      text: cellText,
                      bold: isHeader,
                      size: 24, // 12pt
                      font: "TH Sarabun PSK"
                    })
                  ]
                })
              ]
            });
          });

          tableRows.push(new TableRow({ children: cells }));
        });

        const contextTableDocx = new Table({
          width: { size: 9000, type: WidthType.DXA },
          rows: tableRows
        });

        children.push(contextTableDocx);
        children.push(new Paragraph({ spacing: { after: 150 }, children: [] }));
      }

      // Check if this Part is a standalone Image Grid Part (e.g. Part 2 occupation flashcards)
      const isImageGridPart = part.questions.length > 1 && part.questions.every(q => q.has_image && q.options.length === 0 && (q.question.includes('[รูปภาพประกอบข้อสอบ]') || q.question.trim() === ''));

      if (isImageGridPart) {
        const tableRows: TableRow[] = [];
        const cols = 5;
        const colWidth = Math.floor(9000 / cols);

        for (let i = 0; i < part.questions.length; i += cols) {
          const rowQs = part.questions.slice(i, i + cols);
          const cells: TableCell[] = rowQs.map(q => {
            const cellChildren: any[] = [];
            const imgBase64 = (q.images && q.images.length > 0) ? q.images[0] : q.image_base64;

            if (imgBase64) {
              try {
                const imgBuf = base64ToBuffer(imgBase64);
                cellChildren.push(
                  new Paragraph({
                    alignment: AlignmentType.CENTER,
                    spacing: { before: 60, after: 60 },
                    children: [
                      new ImageRun({
                        data: imgBuf,
                        transformation: { width: 110, height: 110 }
                      })
                    ]
                  })
                );
              } catch (e) {
                // fallback if image error
              }
            }

            cellChildren.push(
              new Paragraph({
                alignment: AlignmentType.CENTER,
                spacing: { before: 40, after: 100 },
                children: [
                  new TextRun({
                    text: `${q.part_q_no}. [ ____________ ]`,
                    size: 22, // 11pt
                    font: "TH Sarabun PSK"
                  })
                ]
              })
            );

            return new TableCell({
              width: { size: colWidth, type: WidthType.DXA },
              borders: {
                top: { style: BorderStyle.NONE, size: 0, color: "auto" },
                bottom: { style: BorderStyle.NONE, size: 0, color: "auto" },
                left: { style: BorderStyle.NONE, size: 0, color: "auto" },
                right: { style: BorderStyle.NONE, size: 0, color: "auto" }
              },
              children: cellChildren
            });
          });

          // Fill empty cells if last row has fewer than 5 items
          while (cells.length < cols) {
            cells.push(
              new TableCell({
                width: { size: colWidth, type: WidthType.DXA },
                borders: {
                  top: { style: BorderStyle.NONE, size: 0, color: "auto" },
                  bottom: { style: BorderStyle.NONE, size: 0, color: "auto" },
                  left: { style: BorderStyle.NONE, size: 0, color: "auto" },
                  right: { style: BorderStyle.NONE, size: 0, color: "auto" }
                },
                children: [new Paragraph({ children: [] })]
              })
            );
          }

          tableRows.push(new TableRow({ children: cells }));
        }

        const gridTable = new Table({
          width: { size: 9000, type: WidthType.DXA },
          rows: tableRows
        });

        children.push(gridTable);
        children.push(new Paragraph({ spacing: { after: 200 }, children: [] }));
      } else {
        // Render Questions in Part
        for (const q of part.questions) {
          renderSingleQuestion(q);
        }
      }
    }
  } else {
    // Fallback: Render questions loop
    for (const q of examData.questions) {
      renderSingleQuestion(q);
    }
  }

  const doc = new Document({
    sections: [
      {
        properties: {},
        children
      }
    ]
  });

  const buffer = await Packer.toBuffer(doc);
  fs.writeFileSync(outputPath, buffer);
}

/**
 * CLI Main function
 */
async function main() {
  const args = process.argv.slice(2);
  const sampleFile = args[0] || path.join(process.cwd(), 'T.1 Final P.5 English.docx');
  const jsonOutputFile = path.join(process.cwd(), 'exam_output.json');
  const docxOutputFile = path.join(process.cwd(), 'output_cleaned.docx');

  console.log(`=================================================`);
  console.log(`Docx Exam Extractor & Renderer POC`);
  console.log(`Target Input File: ${sampleFile}`);
  console.log(`=================================================\n`);

  try {
    console.log(`[Step 1/3] Extracting raw HTML and Text via Mammoth...`);
    const { rawHtml, rawText } = await extractDocx(sampleFile);
    console.log(`-> Extraction successful. HTML length: ${rawHtml.length} chars.`);

    console.log(`[Step 2/3] Parsing HTML into Structured Exam JSON...`);
    const examJSON = parseToExamJSON(rawHtml);
    console.log(`-> Parse successful! Title: "${examJSON.title}"`);
    console.log(`-> Total Questions Found: ${examJSON.questions.length}`);
    
    fs.writeFileSync(jsonOutputFile, JSON.stringify(examJSON, null, 2), 'utf-8');
    console.log(`-> JSON saved to: ${jsonOutputFile}`);

    console.log(`[Step 3/3] Rendering clean .docx using docx library...`);
    await renderToDocx(examJSON, docxOutputFile);
    console.log(`-> Clean .docx exported to: ${docxOutputFile}\n`);

    console.log(`=================================================`);
    console.log(`POC Execution Completed Successfully!`);
    console.log(`=================================================`);

  } catch (error) {
    console.error(`Error during POC execution:`, error);
    process.exit(1);
  }
}

// Run main
main();

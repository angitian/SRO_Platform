# SRO App V2 - Demo Dashboard Specification

## Project Overview

Create a modern, dark-mode demo dashboard for the SRO (Subject-Relationship-Object) Extraction System. This is a single-page application that demonstrates the core functionality of extracting structured knowledge triples from research documents.

**Important**: This is a DEMO/PRESENTATION version only. All data must be hardcoded as mock data (static arrays) in the client-side. No database, no Supabase, no external API calls.

## Architecture Requirements

### Single Page Application (SPA)
- **Layout**: All views in a single page with tab/sidebar navigation
- **File Structure**: All code in ONE file (easy to copy-paste back)
- **Navigation**: Use tabs or sidebar to switch between views
- **State Management**: Simple React useState hooks for view switching

### Data Strategy
- **NO DATABASE**: All data must be hardcoded as static arrays
- **Mock Data**: Use JavaScript arrays with sample data
- **No External APIs**: Simulate all processing with setTimeout and loading states

### Intellectual Property Protection
- **NO REAL PROMPTS**: Do not include actual prompt templates from the system
- **NO DEEP LOGIC**: Use generic placeholders like "Processing extraction logic..."
- **ABSTRACT ALGORITHMS**: Do not reveal actual scoring formulas or regex patterns
- **HIGH-LEVEL DESCRIPTIONS**: Describe functionality at a conceptual level only

## Tech Stack

### Frontend Framework
- **React** (with Vite or create-react-app)
- **TypeScript** (optional but recommended)

### UI Framework & Styling
- **Tailwind CSS** for styling
- **Shadcn UI** for component library
- **Lucide Icons** for iconography

### Theme
- **Dark Mode** as default theme
- Modern, sleek dashboard aesthetic
- High contrast for readability
- Professional color palette (slate, blue, green accents)

## Required Components

### 1. Navigation
- **Sidebar Navigation** with:
  - Dashboard (Home)
  - Upload Documents
  - SRO Results
  - Cross-Plugin Comparison
  - Settings (optional)
- **Active State**: Highlight current tab
- **Responsive**: Collapse to hamburger menu on mobile

### 2. Dashboard (Home Tab)
- **Summary Cards**:
  - Total Documents Processed
  - Total SROs Extracted
  - Average Confidence Score
  - Processing Queue Status
- **Recent Activity**: List of recent extractions
- **Quick Actions**: Buttons to upload, view results, etc.

### 3. Upload Documents Tab
- **File Upload Area**:
  - Drag-and-drop zone
  - File type indicator (PDF, DOCX, TXT)
  - Progress bar simulation
  - Loading spinner during "processing"
- **Upload Simulation**:
  - Show spinner for 2-3 seconds after upload
  - Display "Processing..." status
  - Show success message with mock file info
- **File List**: Display uploaded files with status

### 4. SRO Results Tab
- **SRO Table** with columns:
  - **Subject**: The entity/concept (e.g., "TP53 protein")
  - **Relationship**: The action/relationship (e.g., "inhibits")
  - **Object**: The target entity (e.g., "cell growth")
  - **Confidence Score**: 0.0-1.0 (display as percentage)
  - **Source Section**: Abstract, Methods, Results, etc.
  - **Context**: Brief supporting text
- **Table Features**:
  - Sortable columns
  - Filter by confidence threshold
  - Search functionality
  - Export button (simulated)
- **Visualization**:
  - Simple bar chart showing confidence distribution
  - Pie chart showing relationship types

### 5. Cross-Plugin Comparison Tab
- **Comparison View**:
  - Placeholder for Venn Diagram or similar visualization
  - Show overlap between different analysis plugins
  - Mock data for comparison metrics
- **Graph/Chart Placeholder**:
  - Use a simple, elegant placeholder
  - Label axes appropriately
  - Show mock comparison data
- **Metrics Display**:
  - Comparison scores between plugins
  - Overlap percentages
  - Unique findings per plugin

### 6. Settings Tab (Optional)
- **Theme Toggle**: Dark/Light mode switch
- **Display Settings**:
  - Confidence threshold slider
  - Results per page selector
- **About Section**: System information

## Mock Data Structure

### Sample SRO Data (Static Array)
```javascript
const mockSROData = [
  {
    id: 1,
    subject: "TP53 protein",
    relationship: "inhibits",
    object: "cell proliferation",
    confidence: 0.92,
    section: "Results",
    context: "TP53 was shown to significantly reduce cell growth..."
  },
  {
    id: 2,
    subject: "Chemotherapy",
    relationship: "enhances",
    object: "immune response",
    confidence: 0.85,
    section: "Abstract",
    context: "Treatment with chemotherapy increased immune markers..."
  },
  // Add 15-20 more sample entries
];
```

### Sample Document Data
```javascript
const mockDocuments = [
  {
    id: 1,
    filename: "research_paper_1.pdf",
    uploadDate: "2024-05-15",
    status: "processed",
    sroCount: 42,
    avgConfidence: 0.88
  },
  // Add 5-10 more sample documents
];
```

### Sample Comparison Data
```javascript
const mockComparisonData = {
  plugins: ["SRO Extraction", "KRU Analysis", "Paper Chat"],
  overlap: {
    "SRO-KRU": 0.65,
    "SRO-Paper": 0.72,
    "KRU-Paper": 0.58
  },
  uniqueFindings: {
    "SRO": 28,
    "KRU": 15,
    "Paper": 12
  }
};
```

## Design Guidelines

### Color Scheme (Dark Mode)
- **Background**: slate-950 (#020617)
- **Surface**: slate-900 (#0f172a)
- **Border**: slate-800 (#1e293b)
- **Text Primary**: slate-50 (#f8fafc)
- **Text Secondary**: slate-400 (#94a3b8)
- **Accent Blue**: blue-500 (#3b82f6)
- **Accent Green**: green-500 (#22c55e)
- **Accent Purple**: purple-500 (#a855f7)

### Component Styling
- **Cards**: Rounded corners (rounded-lg), subtle borders, hover effects
- **Buttons**: Primary (blue), Secondary (slate), with proper hover states
- **Tables**: Striped or hover-highlighted rows, sticky headers
- **Inputs**: Dark background, light text, clear focus states
- **Charts**: Use Recharts or similar library for visualizations

### Typography
- **Font**: Inter or system-ui
- **Headings**: Bold, slate-50
- **Body**: Regular, slate-300
- **Mono**: For code/confidence scores

## Implementation Notes

### File Upload Simulation
```javascript
const handleFileUpload = async (file) => {
  setLoading(true);
  // Simulate processing delay
  await new Promise(resolve => setTimeout(resolve, 2500));
  // Add to mock data
  setDocuments([...documents, mockNewDocument]);
  setLoading(false);
  showToast("File processed successfully!");
};
```

### Tab Navigation
```javascript
const [activeTab, setActiveTab] = useState('dashboard');

const renderContent = () => {
  switch(activeTab) {
    case 'dashboard': return <Dashboard />;
    case 'upload': return <Upload />;
    case 'results': return <Results />;
    case 'comparison': return <Comparison />;
    default: return <Dashboard />;
  }
};
```

### Loading States
- Use circular spinners for file processing
- Use skeleton loaders for table data
- Show progress bars for multi-step operations

### Generic Placeholders
- Instead of actual prompts: "System analyzing document structure..."
- Instead of actual scoring: "Calculating confidence metrics..."
- Instead of actual regex: "Applying pattern recognition..."

## Deliverables

### Single File Structure
```javascript
// All imports at top
import React, { useState } from 'react';
import { Button } from '@/components/ui/button';
// ... other imports

// Mock data
const mockData = { ... };

// Components
function Dashboard() { ... }
function Upload() { ... }
function Results() { ... }
function Comparison() { ... }

// Main App
function App() {
  const [activeTab, setActiveTab] = useState('dashboard');
  // ...
  return (
    <div className="min-h-screen bg-slate-950 text-slate-50">
      {/* Sidebar */}
      {/* Content */}
    </div>
  );
}

export default App;
```

## Success Criteria

- [ ] Single HTML/JS file (or single React component file)
- [ ] All data hardcoded as static arrays
- [ ] No database or external API connections
- [ ] Dark mode theme with Tailwind CSS
- [ ] Shadcn UI components used
- [ ] Lucide icons throughout
- [ ] Tab/sidebar navigation working
- [ ] File upload with spinner simulation
- [ ] SRO results table with all required columns
- [ ] Cross-plugin comparison view with placeholder visualization
- [ ] No real prompt templates or deep logic exposed
- [ ] Responsive design
- [ ] Professional, modern appearance

## Additional Notes

- **Performance**: Use React.memo for optimization if needed
- **Accessibility**: Add ARIA labels where appropriate
- **Error Handling**: Show generic error messages (no actual error details)
- **Export**: Add simulated export functionality (console.log only)
- **Persistence**: No localStorage needed (all state resets on refresh)

---

**Purpose**: This spec is for generating a DEMO/PRESENTATION dashboard using Lovable (free plan). The actual production system has complex backend processing, AI agents, and database integration that are NOT to be included in this demo version.

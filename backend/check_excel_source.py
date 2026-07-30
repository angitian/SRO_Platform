#!/usr/bin/env python3
"""
Check Excel source file for core content data
Compare with database to identify if missing data is due to source or ETL
"""

import openpyxl
import sqlite3
from pathlib import Path

EXCEL_PATH = Path(__file__).parent.parent / "obec" / "eng 2551.xlsx"
DB_PATH = Path(__file__).parent.parent / "obec" / "obec_curriculum.db"

def check_excel_source():
    """Check Excel file for core content data"""
    
    if not EXCEL_PATH.exists():
        print(f"Error: Excel file not found at {EXCEL_PATH}")
        return
    
    if not DB_PATH.exists():
        print(f"Error: Database not found at {DB_PATH}")
        return
    
    # Load Excel file
    print(f"Loading Excel file: {EXCEL_PATH}")
    wb = openpyxl.load_workbook(EXCEL_PATH, data_only=True)
    
    print(f"Sheet names: {wb.sheetnames}")
    print()
    
    # First, check what indicators are in the Excel file for ม.1
    print("="*60)
    print("INDICATORS IN EXCEL FILE FOR ม.1:")
    print("="*60)
    
    ws_indicators = wb['indicators']
    headers = [cell.value for cell in ws_indicators[1]]
    print(f"Headers: {headers}")
    
    # Find column indices
    grade_col = headers.index('grade_level') + 1 if 'grade_level' in headers else None
    ind_num_col = headers.index('indicator_number') + 1 if 'indicator_number' in headers else None
    ind_desc_col = headers.index('indicator_description') + 1 if 'indicator_description' in headers else None
    ind_gid_col = headers.index('indicator_group_id') + 1 if 'indicator_group_id' in headers else None
    
    excel_indicators = []
    for row in ws_indicators.iter_rows(min_row=2, values_only=True):
        if row[grade_col-1] and 'ม.1' in str(row[grade_col-1]):
            excel_indicators.append({
                'number': row[ind_num_col-1],
                'description': row[ind_desc_col-1],
                'group_id': row[ind_gid_col-1]
            })
    
    print(f"Found {len(excel_indicators)} indicators for ม.1 in Excel")
    for ind in excel_indicators:
        print(f"  {ind['number']}: {ind['description'][:50]}... (GID: {ind['group_id']})")
    print()
    
    # Check core_content sheet
    print("="*60)
    print("CORE CONTENT IN EXCEL FILE:")
    print("="*60)
    
    ws_core = wb['core_content']
    headers_core = [cell.value for cell in ws_core[1]]
    print(f"Headers: {headers_core}")
    
    grade_col_core = headers_core.index('grade_level') + 1 if 'grade_level' in headers_core else None
    gid_col_core = headers_core.index('indicator_group_id') + 1 if 'indicator_group_id' in headers_core else None
    core_col_core = headers_core.index('core_content') + 1 if 'core_content' in headers_core else None
    
    excel_core_content = {}
    for row in ws_core.iter_rows(min_row=2, values_only=True):
        if row[grade_col_core-1] and 'ม.1' in str(row[grade_col_core-1]):
            gid = row[gid_col_core-1]
            core = row[core_col_core-1]
            excel_core_content[gid] = core
    
    print(f"Found {len(excel_core_content)} core_content entries for ม.1 in Excel")
    for gid, core in excel_core_content.items():
        print(f"  GID {gid}: {str(core)[:50] if core else 'EMPTY'}...")
    print()
    
    # Get indicators from database
    print("="*60)
    print("INDICATORS IN DATABASE FOR ม.1:")
    print("="*60)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT 
            i.indicator_number, 
            i.indicator_description, 
            i.indicator_group_id,
            c.core_content
        FROM indicators i
        LEFT JOIN core_content c ON i.indicator_group_id = c.indicator_group_id
        WHERE i.subject_area = 'ภาษาต่างประเทศ' 
        AND i.grade_level = 'ม.1'
        ORDER BY i.indicator_number
    """)
    
    db_indicators = cursor.fetchall()
    
    print(f"Found {len(db_indicators)} indicators for ม.1 in Database")
    for ind_num, ind_desc, ind_gid, core in db_indicators:
        has_core = bool(core and core.strip())
        status = "✅" if has_core else "❌"
        print(f"  {status} {ind_num}: {ind_desc[:50]}... (GID: {ind_gid})")
        if core:
            print(f"     Core: {str(core)[:50]}...")
    print()
    
    # Compare
    print("="*60)
    print("COMPARISON:")
    print("="*60)
    
    # Check which Excel indicators have core content
    excel_gids = {ind['group_id'] for ind in excel_indicators}
    db_gids = {ind[2] for ind in db_indicators}
    
    print(f"Excel GIDs: {len(excel_gids)} unique")
    print(f"DB GIDs: {len(db_gids)} unique")
    print(f"Missing in DB: {excel_gids - db_gids}")
    print(f"Extra in DB: {db_gids - excel_gids}")
    print()
    
    # Check which GIDs have core content in Excel
    missing_in_excel = []
    for gid in excel_gids:
        if gid not in excel_core_content or not excel_core_content[gid]:
            missing_in_excel.append(gid)
    
    print(f"GIDs without core content in Excel: {len(missing_in_excel)}")
    for gid in missing_in_excel:
        # Find the indicator
        ind = next((i for i in excel_indicators if i['group_id'] == gid), None)
        if ind:
            print(f"  {gid}: {ind['description'][:50]}...")
    print()
    
    conn.close()
    wb.close()

if __name__ == "__main__":
    check_excel_source()

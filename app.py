"""
Image Convert Pro - Python Backend
Handles all image conversions, OCR, and document exports.
"""

import os
import io
import uuid
import tempfile
from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from PIL import Image

# Try importing optional dependencies
try:
    import pillow_heif
    pillow_heif.register_heif_opener()
    HEIF_SUPPORT = True
except ImportError:
    HEIF_SUPPORT = False

try:
    import pytesseract
    pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
    OCR_SUPPORT = True
except ImportError:
    OCR_SUPPORT = False

try:
    from docx import Document
    from docx.shared import Inches, Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    DOCX_SUPPORT = True
except ImportError:
    DOCX_SUPPORT = False

try:
    import openpyxl
    from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
    from openpyxl.chart import BarChart, Reference, Series
    XLSX_SUPPORT = True
except ImportError:
    XLSX_SUPPORT = False

try:
    import rawpy
    RAW_SUPPORT = True
except ImportError:
    RAW_SUPPORT = False

try:
    from psd_tools import PSDImage
    PSD_SUPPORT = True
except ImportError:
    PSD_SUPPORT = False

try:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    CHART_SUPPORT = True
except ImportError:
    CHART_SUPPORT = False

app = Flask(__name__)
CORS(app)

# Configuration
UPLOAD_FOLDER = tempfile.mkdtemp()
MAX_CONTENT_LENGTH = 100 * 1024 * 1024  # 100MB
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

# Supported formats
IMAGE_FORMATS = {
    'jpg': {'mime': 'image/jpeg', 'ext': '.jpg', 'pil_format': 'JPEG'},
    'jpeg': {'mime': 'image/jpeg', 'ext': '.jpeg', 'pil_format': 'JPEG'},
    'png': {'mime': 'image/png', 'ext': '.png', 'pil_format': 'PNG'},
    'webp': {'mime': 'image/webp', 'ext': '.webp', 'pil_format': 'WEBP'},
    'bmp': {'mime': 'image/bmp', 'ext': '.bmp', 'pil_format': 'BMP'},
    'gif': {'mime': 'image/gif', 'ext': '.gif', 'pil_format': 'GIF'},
    'tiff': {'mime': 'image/tiff', 'ext': '.tiff', 'pil_format': 'TIFF'},
    'ico': {'mime': 'image/x-icon', 'ext': '.ico', 'pil_format': 'ICO'},
    'avif': {'mime': 'image/avif', 'ext': '.avif', 'pil_format': 'AVIF'},
    'svg': {'mime': 'image/svg+xml', 'ext': '.svg', 'pil_format': 'SVG'},
}

QUALITY_MAP = {
    'low': 50,
    'medium': 75,
    'high': 90,
    'max': 100,
}


def get_unique_filename(ext):
    """Generate a unique filename."""
    return f"{uuid.uuid4().hex}{ext}"


def open_image(file_storage):
    """Open an image from Flask file storage, handling various formats."""
    filename = file_storage.filename.lower() if file_storage.filename else ''
    
    # Check for RAW files
    raw_extensions = ['.cr2', '.nef', '.arw', '.dng', '.orf', '.rw2', '.pef', '.srw']
    ext = os.path.splitext(filename)[1]
    
    if ext in raw_extensions:
        if not RAW_SUPPORT:
            raise ValueError("RAW file support is not available. Install rawpy.")
        # Save to temp file for rawpy
        temp_path = os.path.join(UPLOAD_FOLDER, get_unique_filename(ext))
        file_storage.save(temp_path)
        try:
            with rawpy.imread(temp_path) as raw:
                rgb = raw.postprocess()
            img = Image.fromarray(rgb)
        finally:
            os.remove(temp_path)
        return img
    
    # Check for PSD files
    if ext == '.psd':
        if not PSD_SUPPORT:
            raise ValueError("PSD file support is not available. Install psd-tools.")
        temp_path = os.path.join(UPLOAD_FOLDER, get_unique_filename(ext))
        file_storage.save(temp_path)
        try:
            psd = PSDImage.open(temp_path)
            img = psd.composite()
        finally:
            os.remove(temp_path)
        return img
    
    # Standard image formats (including HEIC via pillow-heif)
    file_bytes = file_storage.read()
    img = Image.open(io.BytesIO(file_bytes))
    return img


def convert_image(img, target_format, quality=85):
    """Convert a PIL Image to the target format and return bytes."""
    output = io.BytesIO()
    
    fmt_info = IMAGE_FORMATS.get(target_format)
    if not fmt_info:
        raise ValueError(f"Unsupported format: {target_format}")
    
    pil_format = fmt_info['pil_format']
    
    # Handle SVG output — embed raster image as base64 inside SVG
    if pil_format == 'SVG':
        import base64
        png_buffer = io.BytesIO()
        if img.mode not in ('RGBA', 'RGB'):
            img = img.convert('RGBA')
        img.save(png_buffer, format='PNG')
        png_buffer.seek(0)
        b64_data = base64.b64encode(png_buffer.read()).decode('utf-8')
        w, h = img.size
        svg_content = f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"
     width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <image width="{w}" height="{h}" href="data:image/png;base64,{b64_data}"/>
</svg>'''
        output.write(svg_content.encode('utf-8'))
        output.seek(0)
        return output
    
    # Handle RGBA → RGB conversion for formats that don't support alpha
    if pil_format in ('JPEG', 'BMP') and img.mode in ('RGBA', 'LA', 'PA'):
        background = Image.new('RGB', img.size, (255, 255, 255))
        if img.mode == 'RGBA':
            background.paste(img, mask=img.split()[3])
        else:
            background.paste(img)
        img = background
    elif pil_format in ('JPEG', 'BMP') and img.mode != 'RGB':
        img = img.convert('RGB')
    
    # Handle ICO size constraints
    if pil_format == 'ICO':
        if img.size[0] > 256 or img.size[1] > 256:
            img.thumbnail((256, 256), Image.Resampling.LANCZOS)
    
    # Save with appropriate options
    save_kwargs = {'format': pil_format}
    
    if pil_format in ('JPEG', 'WEBP', 'AVIF'):
        save_kwargs['quality'] = quality
    if pil_format == 'JPEG':
        save_kwargs['optimize'] = True
        save_kwargs['progressive'] = True
    if pil_format == 'PNG':
        save_kwargs['optimize'] = True
    if pil_format == 'WEBP':
        save_kwargs['method'] = 4  # Better compression
    
    img.save(output, **save_kwargs)
    output.seek(0)
    return output


@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'features': {
            'heif': HEIF_SUPPORT,
            'ocr': OCR_SUPPORT,
            'docx': DOCX_SUPPORT,
            'xlsx': XLSX_SUPPORT,
            'raw': RAW_SUPPORT,
        },
        'supported_formats': list(IMAGE_FORMATS.keys()),
    })


@app.route('/api/convert', methods=['POST'])
def convert():
    """Convert an image to the target format."""
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    
    file = request.files['file']
    target_format = request.form.get('format', 'jpg').lower()
    quality_preset = request.form.get('quality', 'high').lower()
    
    quality = QUALITY_MAP.get(quality_preset, 85)
    
    if target_format not in IMAGE_FORMATS:
        return jsonify({'error': f'Unsupported target format: {target_format}'}), 400
    
    try:
        img = open_image(file)
        output = convert_image(img, target_format, quality)
        
        fmt_info = IMAGE_FORMATS[target_format]
        original_name = os.path.splitext(file.filename or 'image')[0]
        download_name = f"{original_name}{fmt_info['ext']}"
        
        return send_file(
            output,
            mimetype=fmt_info['mime'],
            as_attachment=True,
            download_name=download_name,
        )
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/batch-convert', methods=['POST'])
def batch_convert():
    """Convert multiple images to the target format, returns a zip."""
    import zipfile
    
    files = request.files.getlist('files')
    target_format = request.form.get('format', 'jpg').lower()
    quality_preset = request.form.get('quality', 'high').lower()
    
    if not files:
        return jsonify({'error': 'No files uploaded'}), 400
    
    quality = QUALITY_MAP.get(quality_preset, 85)
    fmt_info = IMAGE_FORMATS.get(target_format)
    
    if not fmt_info:
        return jsonify({'error': f'Unsupported target format: {target_format}'}), 400
    
    zip_buffer = io.BytesIO()
    
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
        for file in files:
            try:
                img = open_image(file)
                output = convert_image(img, target_format, quality)
                original_name = os.path.splitext(file.filename or 'image')[0]
                zf.writestr(f"{original_name}{fmt_info['ext']}", output.read())
            except Exception as e:
                # Skip failed files, add error note
                zf.writestr(f"{file.filename}_ERROR.txt", str(e))
    
    zip_buffer.seek(0)
    return send_file(
        zip_buffer,
        mimetype='application/zip',
        as_attachment=True,
        download_name=f'converted_images.zip',
    )


@app.route('/api/image-to-text', methods=['POST'])
def image_to_text():
    """Extract text from an image using OCR."""
    if not OCR_SUPPORT:
        return jsonify({'error': 'OCR support not available. Install pytesseract and Tesseract OCR engine.'}), 500
    
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    
    file = request.files['file']
    language = request.form.get('language', 'eng')  # eng, ben, hin, etc.
    
    try:
        img = open_image(file)
        # Improve OCR accuracy
        if img.mode != 'RGB':
            img = img.convert('RGB')
        
        text = pytesseract.image_to_string(img, lang=language)
        
        # Also get detailed data for table extraction
        data = pytesseract.image_to_data(img, lang=language, output_type=pytesseract.Output.DICT)
        
        # Build word-level info
        words = []
        for i in range(len(data['text'])):
            if data['text'][i].strip():
                words.append({
                    'text': data['text'][i],
                    'left': data['left'][i],
                    'top': data['top'][i],
                    'width': data['width'][i],
                    'height': data['height'][i],
                    'confidence': data['conf'][i],
                })
        
        return jsonify({
            'text': text.strip(),
            'word_count': len(text.split()),
            'char_count': len(text),
            'words': words,
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


def detect_table_structure(img, language='eng'):
    """Helper to detect table structure (rows, columns) from an image using spatial OCR data."""
    data = pytesseract.image_to_data(img, lang=language, output_type=pytesseract.Output.DICT)
    
    words = []
    for i in range(len(data['text'])):
        text = data['text'][i].strip()
        if text:
            words.append({
                'text': text,
                'left': data['left'][i],
                'top': data['top'][i],
                'width': data['width'][i],
                'height': data['height'][i],
                'right': data['left'][i] + data['width'][i],
                'bottom': data['top'][i] + data['height'][i],
                'center_y': data['top'][i] + (data['height'][i] / 2)
            })
    
    if not words:
        return None, None

    # Row Clustering
    words.sort(key=lambda x: x['top'])
    rows = []
    current_row = [words[0]]
    for i in range(1, len(words)):
        prev_h = current_row[-1]['height']
        if abs(words[i]['center_y'] - current_row[-1]['center_y']) < prev_h * 0.7:
            current_row.append(words[i])
        else:
            rows.append(sorted(current_row, key=lambda x: x['left']))
            current_row = [words[i]]
    rows.append(sorted(current_row, key=lambda x: x['left']))

    # Combine items in a row (same cell merging)
    processed_rows = []
    for row in rows:
        new_row = []
        if not row: continue
        current_cell = row[0]
        for i in range(1, len(row)):
            if row[i]['left'] - current_cell['right'] < row[i]['height'] * 1.5:
                current_cell['text'] += " " + row[i]['text']
                current_cell['right'] = row[i]['right']
                current_cell['width'] = current_cell['right'] - current_cell['left']
            else:
                new_row.append(current_cell)
                current_cell = row[i]
        new_row.append(current_cell)
        processed_rows.append(new_row)

    # Column Detection
    all_lefts = sorted([c['left'] for r in processed_rows for c in r])
    col_centers = []
    if all_lefts:
        curr_cluster = [all_lefts[0]]
        for i in range(1, len(all_lefts)):
            if all_lefts[i] - curr_cluster[-1] < 50:
                curr_cluster.append(all_lefts[i])
            else:
                col_centers.append(sum(curr_cluster) / len(curr_cluster))
                curr_cluster = [all_lefts[i]]
        col_centers.append(sum(curr_cluster) / len(curr_cluster))
    
    return processed_rows, col_centers


@app.route('/api/image-to-word', methods=['POST'])
def image_to_word():
    """Extract text and tables from image and create a Word document with a chart."""
    if not OCR_SUPPORT:
        return jsonify({'error': 'OCR support not available.'}), 500
    if not DOCX_SUPPORT:
        return jsonify({'error': 'DOCX support not available. Install python-docx.'}), 500
    
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    
    file = request.files['file']
    language = request.form.get('language', 'eng')
    include_image = request.form.get('include_image', 'true').lower() == 'true'
    
    try:
        img = open_image(file)
        if img.mode != 'RGB':
            img = img.convert('RGB')
        
        # Create Word document
        doc = Document()
        title = doc.add_heading('Converted Document', level=1)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        if include_image:
            img_buffer = io.BytesIO()
            img.save(img_buffer, format='PNG')
            img_buffer.seek(0)
            doc.add_heading('Original Image', level=2)
            doc.add_picture(img_buffer, width=Inches(5.5))
        
        # Detect structure
        structure = detect_table_structure(img, language)
        rows, cols = structure if structure else (None, None)
        
        if rows and cols:
            doc.add_heading('Extracted Table', level=2)
            table = doc.add_table(rows=len(rows), cols=len(cols))
            table.style = 'Table Grid'
            
            # For charting
            chart_data = [] # List of tuples (Category, [Values])
            column_names = []

            for r_idx, row in enumerate(rows):
                row_values = []
                for cell in row:
                    # Match to nearest column
                    best_col = 0
                    min_dist = float('inf')
                    for c_idx, center in enumerate(cols):
                        if abs(cell['left'] - center) < min_dist:
                            min_dist = abs(cell['left'] - center)
                            best_col = c_idx
                    
                    word_cell = table.cell(r_idx, best_col)
                    val = cell['text']
                    word_cell.text = val
                    
                    # Try to parse for chart
                    clean_val = val.replace('$', '').replace(',', '').strip()
                    try:
                        row_values.append(float(clean_val))
                    except ValueError:
                        row_values.append(val)

                    # Style headers
                    if r_idx == 0:
                        column_names.append(val)
                        for paragraph in word_cell.paragraphs:
                            for run in paragraph.runs:
                                run.bold = True
                
                if r_idx > 0:
                    chart_data.append(row_values)

            # --- Chart Generation for Word ---
            if CHART_SUPPORT and len(chart_data) > 0 and len(cols) > 1:
                try:
                    # Filter chart data to find numeric columns
                    categories = [r[0] for r in chart_data if isinstance(r[0], (str, int, float))]
                    
                    num_series = []
                    series_labels = []
                    
                    for col_idx in range(1, len(cols)):
                        values = []
                        for row in chart_data:
                            if col_idx < len(row) and col_idx < len(row) and isinstance(row[col_idx], (int, float)):
                                values.append(row[col_idx])
                        
                        if len(values) == len(categories) and len(values) > 0:
                            num_series.append(values)
                            label = column_names[col_idx] if col_idx < len(column_names) else f"Series {col_idx}"
                            series_labels.append(label)

                    if num_series:
                        doc.add_heading('Data Visualization', level=2)
                        
                        # Generate chart with matplotlib
                        plt.figure(figsize=(8, 5))
                        x = range(len(categories))
                        width = 0.8 / len(num_series)
                        
                        for i, series in enumerate(num_series):
                            plt.bar([val + (i * width) for val in x], series, width, label=series_labels[i])
                        
                        plt.xticks([val + (width * (len(num_series)-1) / 2) for val in x], categories, rotation=45)
                        plt.legend()
                        plt.grid(True, axis='y', linestyle='--', alpha=0.7)
                        plt.tight_layout()
                        
                        chart_buffer = io.BytesIO()
                        plt.savefig(chart_buffer, format='png', dpi=150)
                        chart_buffer.seek(0)
                        plt.close()
                        
                        doc.add_picture(chart_buffer, width=Inches(5.8))
                except Exception as chart_err:
                    print(f"Word chart generation failed: {chart_err}")

        else:
            # Fallback to plain text
            text = pytesseract.image_to_string(img, lang=language)
            doc.add_heading('Extracted Text', level=2)
            for part in text.strip().split('\n'):
                if part.strip():
                    doc.add_paragraph(part)
        
        output = io.BytesIO()
        doc.save(output)
        output.seek(0)
        original_name = os.path.splitext(file.filename or 'image')[0]
        
        return send_file(output, mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document', 
                         as_attachment=True, download_name=f'{original_name}_extracted.docx')
    except Exception as e:
        import traceback
        print(traceback.format_exc())
        return jsonify({'error': str(e)}), 500


@app.route('/api/image-to-excel', methods=['POST'])
def image_to_excel():
    """Extract table data from image and create an Excel file with accurate layout and a chart."""
    if not OCR_SUPPORT:
        return jsonify({'error': 'OCR support not available.'}), 500
    if not XLSX_SUPPORT:
        return jsonify({'error': 'XLSX support not available.'}), 500
    
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    
    file = request.files['file']
    language = request.form.get('language', 'eng')
    
    try:
        img = open_image(file)
        if img.mode != 'RGB':
            img = img.convert('RGB')
        
        # Detect structure using helper
        structure = detect_table_structure(img, language)
        if not structure or structure[0] is None or structure[1] is None:
            return jsonify({'error': 'No table structure detected in image.'}), 400
            
        processed_rows, col_centers = structure
        
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Extracted Table"

        thin_border = Border(left=Side(style='thin'), right=Side(style='thin'), 
                            top=Side(style='thin'), bottom=Side(style='thin'))
        header_fill = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")
        font_bold = Font(bold=True)
        center_align = Alignment(horizontal='center', vertical='center', wrap_text=True)

        # Safety check for empty data
        if not processed_rows or not col_centers:
             return jsonify({'error': 'Insufficient table data detected.'}), 400

        max_row = len(processed_rows)
        max_col = len(col_centers)

        # Build grid and convert values to numbers where possible
        for r_idx, row in enumerate(processed_rows, 1):
            for cell in row:
                best_col = 1
                min_dist = float('inf')
                for c_idx, center in enumerate(col_centers, 1):
                    if abs(cell['left'] - center) < min_dist:
                        min_dist = abs(cell['left'] - center)
                        best_col = c_idx
                
                span = 1
                cell_width = cell['width']
                if len(col_centers) > 1:
                    avg_col_width = (max(col_centers) - min(col_centers)) / (len(col_centers) - 1)
                    if cell_width > avg_col_width * 1.2:
                        span = sum(1 for c in col_centers if cell['left'] - 20 <= c <= cell['right'] + 20)
                
                # Attempt value conversion for charting
                val = cell['text']
                try:
                    # Clean currency and comma
                    clean_val = val.replace('$', '').replace(',', '').strip()
                    if '.' in clean_val:
                        val = float(clean_val)
                    else:
                        val = int(clean_val)
                except ValueError:
                    pass

                target_cell = ws.cell(row=r_idx, column=best_col, value=val)
                target_cell.border = thin_border
                target_cell.alignment = center_align
                
                if span > 1:
                    ws.merge_cells(start_row=r_idx, start_column=best_col, 
                                 end_row=r_idx, end_column=best_col + span - 1)
                    for c in range(best_col, best_col + span):
                        ws.cell(row=r_idx, column=c).border = thin_border

                if r_idx == 1 or "Table" in str(val) or "#" in str(val):
                    target_cell.font = font_bold
                    target_cell.fill = header_fill

        # Auto-adjust column widths
        if col_centers:
            for i, _ in enumerate(col_centers, 1):
                ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = 20

        # --- Chart Generation ---
        if max_row > 1 and max_col > 1:
            try:
                # Basic heuristic: If we have numeric data, create a chart
                chart = BarChart()
                chart.type = "col"
                chart.style = 11  # Modern style
                chart.title = ws.cell(row=1, column=1).value or "Chart with Data Table"
                chart.y_axis.title = 'Sample Length (mm)' if 'length' in str(chart.title).lower() else 'Value'
                chart.x_axis.title = 'Test Number' if 'test' in str(chart.title).lower() else 'Category'

                # Enable Data Table below the chart (as shown in user's image)
                from openpyxl.chart.data_table import DataTable
                chart.dTable = DataTable()
                chart.dTable.showHorzBorder = True
                chart.dTable.showVertBorder = True
                chart.dTable.showOutline = True
                chart.dTable.showKeys = True

                # Data starts from row 1 (headers) to max_row, and columns 2 to max_col
                data = Reference(ws, min_col=2, min_row=1, max_row=max_row, max_col=max_col)
                cats = Reference(ws, min_col=1, min_row=2, max_row=max_row)
                
                chart.add_data(data, titles_from_data=True)
                chart.set_categories(cats)
                
                # Custom coloring to match batch style
                chart.legend.position = 'r'
                
                # Place chart on the right of the table
                ws.add_chart(chart, openpyxl.utils.get_column_letter(max_col + 2) + "2")
            except Exception as chart_err:
                print(f"Chart generation failed: {chart_err}")

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        original_name = os.path.splitext(file.filename or 'image')[0]
        return send_file(output, mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                         as_attachment=True, download_name=f'{original_name}_extracted.xlsx')
    except Exception as e:
        import traceback
        print(traceback.format_exc())
        return jsonify({'error': str(e)}), 500


@app.route('/api/resize', methods=['POST'])
def resize_image():
    """Resize an image to specified dimensions."""
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    
    file = request.files['file']
    target_format = request.form.get('format', 'jpg').lower()
    width = request.form.get('width', type=int)
    height = request.form.get('height', type=int)
    maintain_aspect = request.form.get('maintain_aspect', 'true').lower() == 'true'
    quality_preset = request.form.get('quality', 'high').lower()
    
    quality = QUALITY_MAP.get(quality_preset, 85)
    
    if not width and not height:
        return jsonify({'error': 'Please specify width, height, or both'}), 400
    
    try:
        img = open_image(file)
        
        if maintain_aspect:
            if width and height:
                img.thumbnail((width, height), Image.Resampling.LANCZOS)
            elif width:
                ratio = width / img.width
                height = int(img.height * ratio)
                img = img.resize((width, height), Image.Resampling.LANCZOS)
            else:
                ratio = height / img.height
                width = int(img.width * ratio)
                img = img.resize((width, height), Image.Resampling.LANCZOS)
        else:
            if width and height:
                img = img.resize((width, height), Image.Resampling.LANCZOS)
            else:
                return jsonify({'error': 'Both width and height required when not maintaining aspect ratio'}), 400
        
        output = convert_image(img, target_format, quality)
        fmt_info = IMAGE_FORMATS[target_format]
        original_name = os.path.splitext(file.filename or 'image')[0]
        
        return send_file(
            output,
            mimetype=fmt_info['mime'],
            as_attachment=True,
            download_name=f'{original_name}_resized{fmt_info["ext"]}',
        )
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/compress', methods=['POST'])
def compress_image():
    """Compress an image to reduce file size."""
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    
    file = request.files['file']
    target_format = request.form.get('format', 'jpg').lower()
    quality_preset = request.form.get('quality', 'medium').lower()
    max_width = request.form.get('max_width', type=int)
    
    quality = QUALITY_MAP.get(quality_preset, 75)
    
    try:
        img = open_image(file)
        
        # Optionally resize
        if max_width and img.width > max_width:
            ratio = max_width / img.width
            new_height = int(img.height * ratio)
            img = img.resize((max_width, new_height), Image.Resampling.LANCZOS)
        
        output = convert_image(img, target_format, quality)
        fmt_info = IMAGE_FORMATS[target_format]
        original_name = os.path.splitext(file.filename or 'image')[0]
        
        return send_file(
            output,
            mimetype=fmt_info['mime'],
            as_attachment=True,
            download_name=f'{original_name}_compressed{fmt_info["ext"]}',
        )
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    print("=" * 60)
    print("  Image Convert Pro - Backend Server")
    print("=" * 60)
    print(f"  HEIF/HEIC Support: {'✓' if HEIF_SUPPORT else '✗'}")
    print(f"  OCR Support:       {'✓' if OCR_SUPPORT else '✗'}")
    print(f"  Word Export:       {'✓' if DOCX_SUPPORT else '✗'}")
    print(f"  Excel Export:      {'✓' if XLSX_SUPPORT else '✗'}")
    print(f"  RAW Support:       {'✓' if RAW_SUPPORT else '✗'}")
    print(f"  PSD Support:       {'✓' if PSD_SUPPORT else '✗'}")
    print("=" * 60)
    print("  Server: http://localhost:5000")
    print("=" * 60)
    app.run(debug=True, host='0.0.0.0', port=5000)

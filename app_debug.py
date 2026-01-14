from flask import Flask, render_template, request, redirect, url_for, send_file
import pandas as pd
import os
from fuzzywuzzy import fuzz
from werkzeug.utils import secure_filename
from datetime import datetime

print("Starting app initialization...")

# 尝试加载 sentence-transformers 和 numpy，如果不可用则使用模糊匹配作为备选
use_semantic_matching = False
model = None

try:
    print("Attempting to import sentence-transformers...")
    from sentence_transformers import SentenceTransformer
    import numpy as np
    print("Successfully imported sentence-transformers and numpy")
    
    # 模型本地存储路径
    MODEL_DIR = 'models/all-MiniLM-L6-v2'
    print(f"Model directory: {MODEL_DIR}")
    
    # 确保models目录存在
    if not os.path.exists('models'):
        os.makedirs('models')
        print("Created models directory")
    else:
        print("Models directory exists")
    
    # 检查模型目录是否存在
    if os.path.exists(MODEL_DIR):
        print("Model directory exists, loading from local...")
        # 尝试加载模型
        try:
            model = SentenceTransformer(MODEL_DIR)
            print("Successfully loaded model from local directory")
            use_semantic_matching = True
        except Exception as e:
            print(f"Error loading model from local: {str(e)}")
            use_semantic_matching = False
    else:
        print("Model directory does not exist, will need to download")
        # 尝试下载模型
        try:
            print("Downloading model from Hugging Face...")
            model = SentenceTransformer('all-MiniLM-L6-v2')
            print("Successfully downloaded model")
            # 保存模型到本地
            print("Saving model to local directory...")
            model.save(MODEL_DIR)
            print("Successfully saved model to local directory")
            use_semantic_matching = True
        except Exception as e:
            print(f"Error downloading/saving model: {str(e)}")
            use_semantic_matching = False
    
except ImportError as ie:
    print(f"Import error: {str(ie)}")
    print("Warning: sentence-transformers not available. Using fuzzy matching only.")
    use_semantic_matching = False
except Exception as e:
    print(f"Error loading sentence-transformers: {str(e)}")
    use_semantic_matching = False

print(f"use_semantic_matching: {use_semantic_matching}")
print(f"Model object: {model}")

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max size
app.secret_key = 'your_secret_key_here'  # Change this to a secure key

# Path to the master Excel file (Dataset A)
MASTER_FILE_PATH = 'uploads/A.xlsx'

# Allowed file extensions
ALLOWED_EXTENSIONS = {'xlsx'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def process_excel(file_path):
    """Process the uploaded Excel file (Dataset B) against the master file (Dataset A)"""
    try:
        # Load master file (Dataset A)
        if not os.path.exists(MASTER_FILE_PATH):
            return None, "Master file (A.xlsx) not found. Please upload it first."
        
        df_master = pd.read_excel(MASTER_FILE_PATH)
        df_user = pd.read_excel(file_path)
        
        # Check if required columns exist
        required_columns = ['MATERIAL_NAME', 'SUB_MATERIAL_NAME', 'UOM', 'TRANSACTION_TYPE', 'IMLUI_Billable Date', 'IMLUI_Billable Qty', 'IMLUI_Document ID']
        if not all(col in df_user.columns for col in required_columns):
            return None, "Uploaded file is missing required columns."
        
        # Create a dictionary for quick lookup of exact matches
        master_dict = {(row['MATERIAL_NAME'], row['SUB_MATERIAL_NAME'], row['UOM']): (row['TRANSACTION_TYPE'], row['IMLUI_Billable Date'], row['IMLUI_Billable Qty'], row['IMLUI_Document ID']) 
                       for _, row in df_master.iterrows() if pd.notna(row['UOM'])}
        
        # Dictionary to track the matching method used for each row
        matching_methods = {}
        # Dictionary to track the best match scores for each row
        best_match_scores = {}
        # Dictionary to track semantic scores for each row
        semantic_scores = {}
        # Dictionary to track fuzzy scores for each row
        fuzzy_scores = {}
        # Dictionary to track matched master_sub_material for each row
        matched_master_sub_materials = {}
        
        # Process each row in user file
        for index, row in df_user.iterrows():
            # Check if MATERIAL_NAME, SUB_MATERIAL_NAME and UOM have values
            if pd.notna(row['MATERIAL_NAME']) and pd.notna(row['SUB_MATERIAL_NAME']) and pd.notna(row['UOM']):
                material_name = row['MATERIAL_NAME']
                sub_material_name = row['SUB_MATERIAL_NAME']
                uom = row['UOM']
                
                # Check for exact match first
                if (material_name, sub_material_name, uom) in master_dict:
                    transaction_type, billable_date, billable_qty, document_id = master_dict[(material_name, sub_material_name, uom)]
                    df_user.at[index, 'TRANSACTION_TYPE'] = transaction_type
                    df_user.at[index, 'IMLUI_Billable Date'] = billable_date
                    df_user.at[index, 'IMLUI_Billable Qty'] = billable_qty
                    df_user.at[index, 'IMLUI_Document ID'] = document_id
                else:
                    # Perform semantic matching using fuzzy string matching
                    best_match = None
                    best_score = 0
                    best_semantic_score = 0
                    best_fuzzy_score = 0
                    best_master_sub_material = ""
                    best_matching_method = ""
                    
                    for (master_material, master_sub_material, master_uom), values in master_dict.items():
                        # Calculate combined similarity score
                        # For MATERIAL_NAME and UOM, use exact match or character similarity
                        material_score = fuzz.token_sort_ratio(str(material_name), str(master_material))
                        uom_score = fuzz.token_sort_ratio(str(uom), str(master_uom))
                        
                        # For SUB_MATERIAL_NAME, use both semantic similarity and fuzzy matching
                        current_fuzzy_score = fuzz.token_sort_ratio(str(sub_material_name), str(master_sub_material))
                        current_semantic_score = 0
                        
                        if use_semantic_matching and model:
                            try:
                                # Generate embeddings for both strings
                                embedding1 = model.encode(str(sub_material_name))
                                embedding2 = model.encode(str(master_sub_material))
                                # Calculate cosine similarity
                                current_semantic_score = np.dot(embedding1, embedding2) / (np.linalg.norm(embedding1) * np.linalg.norm(embedding2)) * 100
                                # Use weighted average of semantic and fuzzy scores
                                sub_material_score = (current_semantic_score * 0.8 + current_fuzzy_score * 0.2)
                                matching_method = 'AISemanticMapping'  # Using semantic mapping
                            except Exception as e:
                                # Fallback to fuzzy matching only if semantic similarity fails
                                sub_material_score = current_fuzzy_score
                                matching_method = 'FuzzyMapping'  # Using only fuzzy mapping
                        else:
                            # Use fuzzy matching only
                            sub_material_score = current_fuzzy_score
                            matching_method = 'FuzzyMapping'  # Using only fuzzy mapping
                        
                        # Give more weight to SUB_MATERIAL_NAME as it's the most important for semantic matching
                        combined_score = (material_score * 0.2 + sub_material_score * 0.6 + uom_score * 0.2)
                        
                        if combined_score > best_score:
                            best_score = combined_score
                            best_match = values
                            best_matching_method = matching_method
                            best_semantic_score = current_semantic_score
                            best_fuzzy_score = current_fuzzy_score
                            best_master_sub_material = master_sub_material
                    
                    # Use the best match if similarity score is above threshold (e.g., 70)
                    if best_match and best_score > 70:
                        transaction_type, billable_date, billable_qty, document_id = best_match
                        df_user.at[index, 'TRANSACTION_TYPE'] = transaction_type
                        df_user.at[index, 'IMLUI_Billable Date'] = billable_date
                        df_user.at[index, 'IMLUI_Billable Qty'] = billable_qty
                        df_user.at[index, 'IMLUI_Document ID'] = document_id
                        
                        # Store the matching method used for this row
                        matching_methods[index] = best_matching_method
                        best_match_scores[index] = best_score
                        semantic_scores[index] = best_semantic_score
                        fuzzy_scores[index] = best_fuzzy_score
                        matched_master_sub_materials[index] = best_master_sub_material
        
        # Add new columns at the end
        df_user['Match Type'] = ''
        df_user['Semantic Score'] = ''
        df_user['Fuzzy Score'] = ''
        df_user['Final Combined Score'] = ''
        df_user['Matched Master SUB_MATERIAL_NAME'] = ''
        
        # Check each row and mark as exact match or semantic inference
        for index, row in df_user.iterrows():
            if pd.notna(row['MATERIAL_NAME']) and pd.notna(row['SUB_MATERIAL_NAME']) and pd.notna(row['UOM']):
                material_name = row['MATERIAL_NAME']
                sub_material_name = row['SUB_MATERIAL_NAME']
                uom = row['UOM']
                
                # Determine match type
                if (material_name, sub_material_name, uom) in master_dict:
                    df_user.at[index, 'Match Type'] = "Exact Match"
                    df_user.at[index, 'Semantic Score'] = "-"
                    df_user.at[index, 'Fuzzy Score'] = "-"
                    df_user.at[index, 'Final Combined Score'] = "-"
                    df_user.at[index, 'Matched Master SUB_MATERIAL_NAME'] = sub_material_name
                elif index in matching_methods:
                    # Use the matching method stored during processing
                    df_user.at[index, 'Match Type'] = matching_methods[index]
                    df_user.at[index, 'Semantic Score'] = semantic_scores.get(index, "-")
                    df_user.at[index, 'Fuzzy Score'] = fuzzy_scores.get(index, "-")
                    df_user.at[index, 'Final Combined Score'] = best_match_scores.get(index, "-")
                    df_user.at[index, 'Matched Master SUB_MATERIAL_NAME'] = matched_master_sub_materials.get(index, "-")
                else:
                    df_user.at[index, 'Match Type'] = "Unknown"
                    df_user.at[index, 'Semantic Score'] = "-"
                    df_user.at[index, 'Fuzzy Score'] = "-"
                    df_user.at[index, 'Final Combined Score'] = "-"
                    df_user.at[index, 'Matched Master SUB_MATERIAL_NAME'] = "-"
        
        # Generate timestamp for output file name
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        print(f"Generated timestamp: {timestamp}")
        
        # Save the result to a new file with timestamp
        output_file_path = os.path.join(app.config['UPLOAD_FOLDER'], f'MappingResult_{timestamp}.xlsx')
        print(f"Saving result to: {output_file_path}")
        
        try:
            df_user.to_excel(output_file_path, index=False)
            print("Successfully saved result file")
        except Exception as e:
            print(f"Error saving result file: {str(e)}")
            return None, f"Error saving result file: {str(e)}"
        
        return output_file_path, None
        
    except Exception as e:
        print(f"Error in process_excel: {str(e)}")
        import traceback
        traceback.print_exc()
        return None, str(e)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return redirect(request.url)
    
    file = request.files['file']
    
    if file.filename == '':
        return redirect(request.url)
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(file_path)
        
        # Process the file
        output_file, error = process_excel(file_path)
        
        if error:
            return render_template('index.html', error=error)
        
        # Extract the filename from the output_file path
        filename = os.path.basename(output_file)
        return send_file(output_file, as_attachment=True, download_name=filename)
    
    return redirect(request.url)

@app.route('/admin')
def admin():
    return render_template('admin.html')

@app.route('/admin/upload_master', methods=['POST'])
def upload_master():
    if 'file' not in request.files:
        return redirect(url_for('admin'))
    
    file = request.files['file']
    
    if file.filename == '':
        return redirect(url_for('admin'))
    
    if file and allowed_file(file.filename):
        # Save the file as A.xlsx (overwrite if exists)
        file_path = MASTER_FILE_PATH
        file.save(file_path)
        return render_template('admin.html', message='Master file (A.xlsx) uploaded successfully!')
    
    return redirect(url_for('admin'))

if __name__ == '__main__':
    print("Starting main execution...")
    # Ensure uploads directory exists
    if not os.path.exists(app.config['UPLOAD_FOLDER']):
        os.makedirs(app.config['UPLOAD_FOLDER'])
        print("Created uploads directory")
    else:
        print("Uploads directory exists")
    
    print(f"use_semantic_matching: {use_semantic_matching}")
    print(f"Model object: {model}")
    print("Starting Flask server...")
    
    try:
        app.run(host='0.0.0.0', port=5000, debug=True)
    except Exception as e:
        print(f"Error starting server: {str(e)}")
        import traceback
        traceback.print_exc()

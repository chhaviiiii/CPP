from flask import Flask, render_template, request, redirect, url_for, flash, send_file, jsonify
import os
import tempfile
import shutil
from werkzeug.utils import secure_filename
from survey_analyzer import SurveyAnalysisPDFSystem
from course_analysis_by_number import CourseAnalysisByNumber
from comprehensive_course_section_analysis import ComprehensiveCourseSectionAnalysis
import uuid

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'  # Change this in production

# Configuration
UPLOAD_FOLDER = 'uploads'
RESULTS_FOLDER = 'results'
ALLOWED_EXTENSIONS = {'csv'}

# Create directories if they don't exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(RESULTS_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        flash('No file selected')
        return redirect(url_for('index'))
    
    file = request.files['file']
    if file.filename == '':
        flash('No file selected')
        return redirect(url_for('index'))
    
    # Get analysis type from form
    analysis_type = request.form.get('analysis_type', 'facilitator')
    
    if file and allowed_file(file.filename):
        try:
            # Generate unique session ID
            session_id = str(uuid.uuid4())
            session_folder = os.path.join(RESULTS_FOLDER, session_id)
            os.makedirs(session_folder, exist_ok=True)
            
            # Save uploaded file
            filename = secure_filename(file.filename)
            file_path = os.path.join(session_folder, filename)
            file.save(file_path)
            
            # Run analysis based on selected type
            if analysis_type == 'comprehensive_section':
                # Comprehensive Section Analysis (by course section)
                analyzer = ComprehensiveCourseSectionAnalysis([file_path], filter_sections=None)
                generated_files = analyzer.generate_all_section_reports()
                # Move generated PDFs from course_section_analysis_reports to session folder
                source_folder = 'course_section_analysis_reports'
                if os.path.exists(source_folder):
                    # Walk through all subdirectories to find PDFs
                    for root, dirs, files in os.walk(source_folder):
                        for pdf_file in files:
                            if pdf_file.endswith('.pdf'):
                                source_path = os.path.join(root, pdf_file)
                                dest_path = os.path.join(session_folder, pdf_file)
                                shutil.move(source_path, dest_path)
            elif analysis_type == 'course_number':
                # Course Number Analysis
                analyzer = CourseAnalysisByNumber([file_path])
                analyzer.analyze_all_courses()
                # Move generated PDFs to session folder
                source_folder = 'analysis_pdf_reports'
                if os.path.exists(source_folder):
                    for pdf_file in os.listdir(source_folder):
                        if pdf_file.endswith('.pdf'):
                            shutil.move(
                                os.path.join(source_folder, pdf_file),
                                os.path.join(session_folder, pdf_file)
                            )
            else:
                # CompSci Template - Course Instructor Analysis (default)
                separation_method = 'facilitator'
                analyzer = SurveyAnalysisPDFSystem(file_path, separation_method)
                analyzer.generate_all_pdf_reports()
                # Move generated PDFs to session folder
                source_folder = 'analysis_pdf_reports'
                if os.path.exists(source_folder):
                    for pdf_file in os.listdir(source_folder):
                        if pdf_file.endswith('.pdf'):
                            shutil.move(
                                os.path.join(source_folder, pdf_file),
                                os.path.join(session_folder, pdf_file)
                            )
            
            # Get list of generated files
            pdf_files = [f for f in os.listdir(session_folder) if f.endswith('.pdf')]
            
            return render_template('results.html', 
                                 session_id=session_id, 
                                 pdf_files=pdf_files,
                                 total_files=len(pdf_files),
                                 analysis_type=analysis_type)
            
        except Exception as e:
            flash(f'Error processing file: {str(e)}')
            return redirect(url_for('index'))
    
    else:
        flash('Invalid file type. Please upload a CSV file.')
        return redirect(url_for('index'))

@app.route('/download/<session_id>/<filename>')
def download_file(session_id, filename):
    file_path = os.path.join(RESULTS_FOLDER, session_id, filename)
    if os.path.exists(file_path):
        return send_file(file_path, as_attachment=True)
    else:
        flash('File not found')
        return redirect(url_for('index'))

@app.route('/results/<session_id>')
def view_results(session_id):
    session_folder = os.path.join(RESULTS_FOLDER, session_id)
    if os.path.exists(session_folder):
        pdf_files = [f for f in os.listdir(session_folder) if f.endswith('.pdf')]
        return render_template('results.html', 
                             session_id=session_id, 
                             pdf_files=pdf_files,
                             total_files=len(pdf_files),
                             analysis_type='unknown')
    else:
        flash('Results not found')
        return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=3000)

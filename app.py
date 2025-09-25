import os
import re
import uuid
import time
from flask import Flask, request, render_template, jsonify, send_from_directory
from werkzeug.utils import secure_filename
import docx
import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize, sent_tokenize
from nltk.stem import PorterStemmer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
import json

# Download required NLTK data
def ensure_nltk_data():
    """Ensure all required NLTK data is available"""
    resources = [
        ('tokenizers/punkt', 'punkt'),
        ('tokenizers/punkt_tab', 'punkt_tab'),
        ('corpora/stopwords', 'stopwords')
    ]
    
    for resource_path, resource_name in resources:
        try:
            nltk.data.find(resource_path)
        except LookupError:
            print(f"Downloading NLTK resource: {resource_name}")
            nltk.download(resource_name, quiet=True)

# Initialize NLTK data
ensure_nltk_data()

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['UPLOAD_FOLDER'] = 'uploads'

# Create uploads directory if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

ALLOWED_EXTENSIONS = {'txt', 'docx'}

# Store uploaded files temporarily (in production, use Redis or database)
uploaded_files = {}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def extract_text_from_file(filepath):
    """Extract text from .txt or .docx files"""
    if filepath.endswith('.docx'):
        try:
            doc = docx.Document(filepath)
            text = '\n'.join([paragraph.text for paragraph in doc.paragraphs])
            return text
        except Exception as e:
            return f"Error reading docx: {str(e)}"
    elif filepath.endswith('.txt'):
        try:
            with open(filepath, 'r', encoding='utf-8') as file:
                return file.read()
        except Exception as e:
            return f"Error reading txt: {str(e)}"
    return ""

def nlp_preprocessing_pipeline(text):
    """Comprehensive NLP preprocessing with detailed logging"""
    steps = {}
    
    # Step 1: Original text
    steps['original_text'] = text[:500] + "..." if len(text) > 500 else text
    steps['original_length'] = len(text)
    
    # Step 2: Lowercasing
    lowercased = text.lower()
    steps['lowercased'] = lowercased[:500] + "..." if len(lowercased) > 500 else lowercased
    
    # Step 3: Sentence segmentation
    try:
        sentences = sent_tokenize(text)
    except LookupError:
        # Fallback to simple sentence splitting if punkt tokenizer fails
        sentences = text.split('. ')
        sentences = [s.strip() + '.' for s in sentences if s.strip()]
    
    steps['sentences'] = {
        'count': len(sentences),
        'sample': sentences[:3] if sentences else []
    }
    
    # Step 4: Tokenization
    try:
        tokens = word_tokenize(lowercased)
    except LookupError:
        # Fallback to simple word splitting if punkt tokenizer fails
        import re
        tokens = re.findall(r'\b\w+\b', lowercased)
    
    steps['tokens'] = {
        'count': len(tokens),
        'sample': tokens[:20]
    }
    
    # Step 5: Remove punctuation and special characters
    clean_tokens = [token for token in tokens if token.isalnum()]
    steps['clean_tokens'] = {
        'count': len(clean_tokens),
        'sample': clean_tokens[:20],
        'removed_count': len(tokens) - len(clean_tokens)
    }
    
    # Step 6: Remove stopwords
    try:
        stop_words = set(stopwords.words('english'))
    except LookupError:
        # Fallback stopwords if NLTK resource is not available
        stop_words = {'i', 'me', 'my', 'myself', 'we', 'our', 'ours', 'ourselves', 'you', 'your', 'yours', 
                     'yourself', 'yourselves', 'he', 'him', 'his', 'himself', 'she', 'her', 'hers', 
                     'herself', 'it', 'its', 'itself', 'they', 'them', 'their', 'theirs', 'themselves', 
                     'what', 'which', 'who', 'whom', 'this', 'that', 'these', 'those', 'am', 'is', 'are', 
                     'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'having', 'do', 'does', 
                     'did', 'doing', 'a', 'an', 'the', 'and', 'but', 'if', 'or', 'because', 'as', 'until', 
                     'while', 'of', 'at', 'by', 'for', 'with', 'through', 'during', 'before', 'after', 
                     'above', 'below', 'up', 'down', 'in', 'out', 'on', 'off', 'over', 'under', 'again', 
                     'further', 'then', 'once'}
    
    # Add Indonesian stopwords
    indonesian_stopwords = {'dan', 'atau', 'yang', 'adalah', 'dengan', 'untuk', 'pada', 'dalam', 'dari', 'ke', 'ini', 'itu', 'akan', 'dapat', 'telah', 'sudah', 'juga', 'tidak', 'ada', 'sebagai'}
    stop_words.update(indonesian_stopwords)
    
    filtered_tokens = [word for word in clean_tokens if word not in stop_words and len(word) > 2]
    steps['filtered_tokens'] = {
        'count': len(filtered_tokens),
        'sample': filtered_tokens[:20],
        'stopwords_removed': len(clean_tokens) - len(filtered_tokens)
    }
    
    # Step 7: Stemming
    stemmer = PorterStemmer()
    stemmed_tokens = [stemmer.stem(word) for word in filtered_tokens]
    steps['stemmed_tokens'] = {
        'count': len(stemmed_tokens),
        'sample': stemmed_tokens[:20]
    }
    
    # Step 8: Section segmentation
    sections = segment_document_sections(text)
    steps['sections'] = sections
    
    return steps, ' '.join(filtered_tokens)

def segment_document_sections(text):
    """Segment document into logical sections"""
    sections = {}
    text_lower = text.lower()
    
    # Define section patterns with positions
    section_patterns = {
        'header': r'(e-issn|p-issn)',
        'title': r'^[A-Z][^.!?]*$',  # First capitalized line without punctuation
        'authors': r'[A-Z][a-z]+\s+[A-Z][a-z]+.*@.*',
        'abstract_en': r'abstract\s*[:\n]',
        'abstract_id': r'abstrak\s*[:\n]',
        'keywords_en': r'keywords\s*:',
        'keywords_id': r'kata kunci\s*:',
        'introduction': r'(introduction|pendahuluan)',
        'methodology': r'(methodology|methods?|metode penelitian)',
        'results': r'(results?|hasil).*?(discussion|pembahasan)',
        'conclusion': r'(conclusion|kesimpulan)',
        'references': r'(references?|referensi|daftar pustaka)'
    }
    
    for section_name, pattern in section_patterns.items():
        matches = list(re.finditer(pattern, text_lower, re.IGNORECASE | re.MULTILINE))
        sections[section_name] = {
            'found': len(matches) > 0,
            'count': len(matches),
            'positions': [{'start': m.start(), 'end': m.end(), 'text': m.group()} for m in matches]
        }
    
    return sections

def validate_ainet_header(text):
    """Validate AINET journal header format with detailed logging"""
    patterns = [
        r'e-ISSN\s*:\s*2686\s*[–-]\s*1917',
        r'p-ISSN\s*:\s*2657\s*[–-]\s*0653'
    ]
    
    results = []
    for i, pattern in enumerate(patterns):
        match = re.search(pattern, text, re.IGNORECASE)
        results.append({
            'pattern': pattern,
            'type': 'e-ISSN' if i == 0 else 'p-ISSN',
            'match': bool(match),
            'position': match.start() if match else None,
            'text': match.group() if match else None
        })
    
    return {
        'valid': all(r['match'] for r in results),
        'details': results
    }

def validate_title_format(text):
    """Validate title format with detailed analysis"""
    lines = text.split('\n')
    title_candidates = []
    
    for i, line in enumerate(lines[:15]):  # Check first 15 lines
        line = line.strip()
        if 10 < len(line) < 200 and not re.search(r'(abstract|author|email|@)', line, re.IGNORECASE):
            words = line.split()
            if len(words) > 2:
                # Check title case
                title_case_words = sum(1 for word in words if word[0].isupper() or word.lower() in ['and', 'or', 'the', 'of', 'in', 'on', 'at', 'to', 'for', 'with'])
                title_case_ratio = title_case_words / len(words)
                
                title_candidates.append({
                    'line_number': i + 1,
                    'text': line,
                    'word_count': len(words),
                    'title_case_ratio': title_case_ratio,
                    'is_valid': title_case_ratio > 0.6
                })
    
    valid_titles = [t for t in title_candidates if t['is_valid']]
    
    return {
        'valid': len(valid_titles) > 0,
        'candidates': title_candidates,
        'best_match': valid_titles[0] if valid_titles else None
    }

def validate_authors_format(text):
    """Validate authors format with detailed pattern matching"""
    patterns = {
        'author_names': r'([A-Z][a-zA-Z\s]+(?:\d+|[¹²³⁴⁵⁶⁷⁸⁹⁰])*)',
        'email_addresses': r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}',
        'affiliations': r'\d+\s*[A-Za-z\s,]+(University|Institut|College|Department)',
        'numbered_authors': r'[A-Z][a-zA-Z\s]+[¹²³⁴⁵⁶⁷⁸⁹⁰\d]+'
    }
    
    results = {}
    for pattern_name, pattern in patterns.items():
        matches = list(re.finditer(pattern, text, re.IGNORECASE))
        results[pattern_name] = {
            'count': len(matches),
            'matches': [{'text': m.group(), 'position': m.start()} for m in matches[:5]]  # Limit to first 5
        }
    
    return {
        'authors_detected': results['author_names']['count'] > 0,
        'emails_found': results['email_addresses']['count'] > 0,
        'affiliations_found': results['affiliations']['count'] > 0,
        'numbered_format': results['numbered_authors']['count'] > 0,
        'details': results
    }

def validate_abstract_keywords(text):
    """Validate abstract and keywords with position tracking"""
    patterns = {
        'abstract_en': r'Abstract\s*[:\n](.*?)(?=Keywords|Kata kunci|Abstrak|Introduction|Pendahuluan|\n\n|\Z)',
        'abstract_id': r'Abstrak\s*[:\n](.*?)(?=Keywords|Kata kunci|Abstract|Introduction|Pendahuluan|\n\n|\Z)',
        'keywords_en': r'Keywords\s*:(.*?)(?=Kata kunci|Introduction|Pendahuluan|\n\n|\Z)',
        'keywords_id': r'Kata kunci\s*:(.*?)(?=Keywords|Introduction|Pendahuluan|\n\n|\Z)'
    }
    
    results = {}
    for pattern_name, pattern in patterns.items():
        match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
        if match:
            content = match.group(1).strip() if len(match.groups()) > 0 else match.group()
            word_count = len(content.split()) if content else 0
            results[pattern_name] = {
                'found': True,
                'content': content[:200] + "..." if len(content) > 200 else content,
                'word_count': word_count,
                'position': match.start()
            }
        else:
            results[pattern_name] = {
                'found': False,
                'content': '',
                'word_count': 0,
                'position': None
            }
    
    return results

def validate_required_sections(text):
    """Validate presence of required sections with regex logging"""
    sections = {
        'pendahuluan': {
            'patterns': [r'\bPendahuluan\b', r'\bIntroduction\b'],
            'required': True
        },
        'metode': {
            'patterns': [r'\bMetode Penelitian\b', r'\bMethodology\b', r'\bMethods\b'],
            'required': True
        },
        'hasil': {
            'patterns': [r'\bHasil dan Pembahasan\b', r'\bResults and Discussion\b', r'\bResults\b'],
            'required': True
        },
        'kesimpulan': {
            'patterns': [r'\bKesimpulan\b', r'\bConclusion\b'],
            'required': True
        },
        'referensi': {
            'patterns': [r'\bReferensi\b', r'\bReferences\b', r'\bDaftar Pustaka\b'],
            'required': True
        }
    }
    
    regex_log = []
    
    for section_key, section_data in sections.items():
        section_found = False
        section_matches = []
        
        for pattern in section_data['patterns']:
            matches = list(re.finditer(pattern, text, re.IGNORECASE))
            for match in matches:
                section_matches.append({
                    'pattern': pattern,
                    'position': match.start(),
                    'text': match.group()
                })
                section_found = True
            
            regex_log.append({
                'section': section_key,
                'pattern': pattern,
                'match': len(matches) > 0,
                'count': len(matches),
                'positions': [m.start() for m in matches]
            })
        
        sections[section_key]['found'] = section_found
        sections[section_key]['matches'] = section_matches
    
    return sections, regex_log

def validate_reference_format(text):
    """Validate reference formatting with detailed pattern analysis"""
    patterns = {
        'ieee_numbered': r'\[\d+\]',
        'apa_style': r'\([A-Za-z]+,?\s*\d{4}\)',
        'numbered_list': r'^\s*\d+\.\s+',
        'doi_pattern': r'doi:\s*[0-9.]+/[^\s]+',
        'url_pattern': r'https?://[^\s]+'
    }
    
    results = {}
    for pattern_name, pattern in patterns.items():
        matches = list(re.finditer(pattern, text, re.IGNORECASE | re.MULTILINE))
        results[pattern_name] = {
            'count': len(matches),
            'matches': [{'text': m.group(), 'position': m.start()} for m in matches[:10]]  # Limit to first 10
        }
    
    # Determine primary reference style
    ieee_count = results['ieee_numbered']['count']
    apa_count = results['apa_style']['count']
    
    primary_style = 'ieee' if ieee_count > apa_count else 'apa' if apa_count > 0 else 'unknown'
    
    return {
        'ieee_style': ieee_count > 0,
        'apa_style': apa_count > 0,
        'primary_style': primary_style,
        'ieee_count': ieee_count,
        'apa_count': apa_count,
        'details': results
    }

def perform_comprehensive_ainet_validation(template_text, submission_text):
    """Perform complete AINET format validation with detailed logging"""
    
    # NLP preprocessing for both documents
    template_nlp, template_processed = nlp_preprocessing_pipeline(template_text)
    submission_nlp, submission_processed = nlp_preprocessing_pipeline(submission_text)
    
    # Validate submission document with detailed logging
    validation_results = {
        'header_issn': validate_ainet_header(submission_text),
        'title_format': validate_title_format(submission_text),
        'authors_format': validate_authors_format(submission_text),
        'abstract_keywords': validate_abstract_keywords(submission_text),
        'required_sections': {},
        'reference_format': validate_reference_format(submission_text)
    }
    
    # Get sections and regex log
    sections, regex_log = validate_required_sections(submission_text)
    validation_results['required_sections'] = sections
    
    # Calculate overall compliance score
    score_components = []
    
    # Header ISSN (10%)
    score_components.append(10 if validation_results['header_issn']['valid'] else 0)
    
    # Title format (10%)
    score_components.append(10 if validation_results['title_format']['valid'] else 0)
    
    # Authors format (15%)
    authors = validation_results['authors_format']
    author_score = 0
    if authors['authors_detected']:
        author_score += 5
    if authors['emails_found']:
        author_score += 5
    if authors['numbered_format']:
        author_score += 5
    score_components.append(author_score)
    
    # Abstract & Keywords (25%)
    abstract_kw = validation_results['abstract_keywords']
    abstract_score = 0
    if abstract_kw['abstract_en']['found']:
        abstract_score += 8
    if abstract_kw['abstract_id']['found']:
        abstract_score += 8
    if abstract_kw['keywords_en']['found']:
        abstract_score += 4.5
    if abstract_kw['keywords_id']['found']:
        abstract_score += 4.5
    score_components.append(abstract_score)
    
    # Required sections (30%)
    section_score = sum(6 for section in sections.values() if section['found'])
    score_components.append(section_score)
    
    # Reference format (10%)
    ref_format = validation_results['reference_format']
    ref_score = 10 if ref_format['ieee_style'] else 0
    score_components.append(ref_score)
    
    overall_score = sum(score_components)
    
    # Prepare comprehensive output
    output = {
        'overall_score': overall_score,
        'score_breakdown': {
            'header_issn': score_components[0],
            'title_format': score_components[1],
            'authors_format': score_components[2],
            'abstract_keywords': score_components[3],
            'required_sections': score_components[4],
            'reference_format': score_components[5]
        },
        'validation_results': validation_results,
        'regex_log': regex_log,
        'nlp_steps': {
            'template': template_nlp,
            'submission': submission_nlp
        },
        'missing_sections': [k for k, v in sections.items() if not v['found']],
        'template_word_count': len(template_text.split()),
        'submission_word_count': len(submission_text.split())
    }
    
    return output

def cleanup_old_files():
    """Clean up files older than 1 hour"""
    current_time = time.time()
    for session_id, file_info in list(uploaded_files.items()):
        if current_time - file_info['timestamp'] > 3600:  # 1 hour
            try:
                if os.path.exists(file_info['template_path']):
                    os.remove(file_info['template_path'])
                if os.path.exists(file_info['target_path']):
                    os.remove(file_info['target_path'])
                del uploaded_files[session_id]
            except Exception as e:
                print(f"Error cleaning up files: {e}")

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload_files', methods=['POST'])
def upload_files():
    """Handle file upload separately"""
    if 'template' not in request.files or 'target' not in request.files:
        return jsonify({'success': False, 'error': 'Kedua file template dan submission diperlukan'}), 400
    
    template_file = request.files['template']
    target_file = request.files['target']
    
    if template_file.filename == '' or target_file.filename == '':
        return jsonify({'success': False, 'error': 'Tidak ada file yang dipilih'}), 400
    
    if not (allowed_file(template_file.filename) and allowed_file(target_file.filename)):
        return jsonify({'success': False, 'error': 'Hanya file .txt dan .docx yang diizinkan'}), 400
    
    try:
        # Clean up old files periodically
        cleanup_old_files()
        
        # Generate unique session ID
        session_id = str(uuid.uuid4())
        
        # Save uploaded files with unique names
        template_filename = f"{session_id}_template_{secure_filename(template_file.filename)}"
        target_filename = f"{session_id}_target_{secure_filename(target_file.filename)}"
        
        template_path = os.path.join(app.config['UPLOAD_FOLDER'], template_filename)
        target_path = os.path.join(app.config['UPLOAD_FOLDER'], target_filename)
        
        template_file.save(template_path)
        target_file.save(target_path)
        
        # Store file paths in memory (use Redis or database in production)
        uploaded_files[session_id] = {
            'template_path': template_path,
            'target_path': target_path,
            'timestamp': time.time()
        }
        
        return jsonify({
            'success': True,
            'filePaths': {
                'session_id': session_id,
                'template_name': template_file.filename,
                'target_name': target_file.filename
            }
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': f'Gagal mengunggah file: {str(e)}'}), 500

@app.route('/validate', methods=['POST'])
def validate_documents():
    """Handle document validation after upload"""
    try:
        data = request.get_json()
        session_id = data.get('session_id')
        
        if not session_id or session_id not in uploaded_files:
            return jsonify({'success': False, 'error': 'File tidak ditemukan atau sudah kadaluarsa'}), 400
        
        file_info = uploaded_files[session_id]
        template_path = file_info['template_path']
        target_path = file_info['target_path']
        
        # Check if files still exist
        if not os.path.exists(template_path) or not os.path.exists(target_path):
            return jsonify({'success': False, 'error': 'File tidak ditemukan'}), 400
        
        # Extract text from files
        template_text = extract_text_from_file(template_path)
        target_text = extract_text_from_file(target_path)
        
        if template_text.startswith('Error') or target_text.startswith('Error'):
            return jsonify({'success': False, 'error': 'Gagal mengekstrak teks dari file'}), 500
        
        # Perform comprehensive AINET validation
        results = perform_comprehensive_ainet_validation(template_text, target_text)
        
        # Clean up files after validation
        try:
            os.remove(template_path)
            os.remove(target_path)
            del uploaded_files[session_id]
        except Exception as e:
            print(f"Error cleaning up files: {e}")
        
        return jsonify({
            'success': True,
            'results': results
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': f'Pemrosesan gagal: {str(e)}'}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000) 

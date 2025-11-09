"""
Flask Web Application - File Explorer with Edit Capabilities
===========================================================

This application provides a secure file explorer interface with the following features:
- Browse files and folders in a tree structure
- View and edit file contents
- Save edited files
- Restart server functionality

Security Features:
- Token-based authentication
- Path traversal attack prevention
- BASE_DIR restriction (no access outside allowed directory)
"""

import os
import json
from flask import Flask, render_template, request, jsonify, abort
from werkzeug.utils import secure_filename
import subprocess
from pathlib import Path

# Initialize Flask app
app = Flask(__name__)

# ============================================================================
# CONFIGURATION
# ============================================================================

# Base directory - all file operations are restricted to this directory
# Change this to your desired base directory
BASE_DIR = os.path.expanduser("~/file_explorer_base")

# Authentication token - change this in production!
# In production, use environment variable: os.getenv('AUTH_TOKEN', 'your-secret-token')
AUTH_TOKEN = os.getenv('AUTH_TOKEN', 'your-secret-token-here-change-in-production')

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def verify_token():
    """
    Verify authentication token from request headers or query parameters.
    Returns True if token is valid, otherwise aborts with 401.
    """
    token = request.headers.get('X-Auth-Token') or request.args.get('token')
    if token != AUTH_TOKEN:
        abort(401, description="Invalid or missing authentication token")
    return True

def normalize_path(path):
    """
    Normalize and secure a file path.
    
    Args:
        path: Relative or absolute path string
        
    Returns:
        Normalized absolute path within BASE_DIR
        
    Raises:
        ValueError: If path tries to escape BASE_DIR (path traversal attack)
    """
    if not path:
        return BASE_DIR
    
    # Remove leading slash if present (make it relative)
    if path.startswith('/'):
        path = path[1:]
    
    # Join with BASE_DIR
    full_path = os.path.join(BASE_DIR, path)
    
    # Resolve to absolute path (handles .. and .)
    full_path = os.path.abspath(full_path)
    
    # Ensure the resolved path is still within BASE_DIR
    base_dir_abs = os.path.abspath(BASE_DIR)
    if not full_path.startswith(base_dir_abs):
        raise ValueError("Path traversal detected: attempted access outside BASE_DIR")
    
    return full_path

def ensure_base_dir():
    """Create BASE_DIR if it doesn't exist."""
    os.makedirs(BASE_DIR, exist_ok=True)

# ============================================================================
# API ENDPOINTS
# ============================================================================

@app.route('/')
def index():
    """
    Serve the main HTML page.
    """
    return render_template('index.html')

@app.route('/api/list', methods=['GET'])
def list_directory():
    """
    List files and folders in a given directory.
    
    Query Parameters:
        path: Relative path from BASE_DIR (default: empty string = root)
        token: Authentication token (or use X-Auth-Token header)
    
    Returns:
        JSON object with 'folders' and 'files' arrays
    """
    try:
        verify_token()
        
        # Get path from query parameter
        path = request.args.get('path', '')
        
        # Normalize and secure the path
        dir_path = normalize_path(path)
        
        # Ensure it's a directory
        if not os.path.isdir(dir_path):
            return jsonify({'error': 'Path is not a directory'}), 400
        
        # List directory contents
        items = []
        try:
            items = os.listdir(dir_path)
        except PermissionError:
            return jsonify({'error': 'Permission denied'}), 403
        
        # Separate folders and files
        folders = []
        files = []
        
        for item in items:
            item_path = os.path.join(dir_path, item)
            # Skip hidden files/folders (optional - remove if you want to show them)
            if item.startswith('.'):
                continue
            
            if os.path.isdir(item_path):
                folders.append(item)
            else:
                files.append(item)
        
        # Sort alphabetically
        folders.sort()
        files.sort()
        
        return jsonify({
            'folders': folders,
            'files': files,
            'path': path
        })
    
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@app.route('/api/read', methods=['GET'])
def read_file():
    """
    Read the contents of a file.
    
    Query Parameters:
        path: Relative path to file from BASE_DIR
        token: Authentication token (or use X-Auth-Token header)
    
    Returns:
        JSON object with 'content' (file text) and 'path'
    """
    try:
        verify_token()
        
        # Get path from query parameter
        path = request.args.get('path', '')
        if not path:
            return jsonify({'error': 'Path parameter is required'}), 400
        
        # Normalize and secure the path
        file_path = normalize_path(path)
        
        # Ensure it's a file
        if not os.path.isfile(file_path):
            return jsonify({'error': 'Path is not a file'}), 400
        
        # Check file size (prevent reading huge files)
        file_size = os.path.getsize(file_path)
        MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB limit
        if file_size > MAX_FILE_SIZE:
            return jsonify({'error': f'File too large (max {MAX_FILE_SIZE} bytes)'}), 400
        
        # Read file content
        try:
            # Try to read as text (UTF-8)
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except UnicodeDecodeError:
            # If not text, return error
            return jsonify({'error': 'File is not a text file (binary content detected)'}), 400
        except PermissionError:
            return jsonify({'error': 'Permission denied'}), 403
        
        return jsonify({
            'content': content,
            'path': path
        })
    
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@app.route('/api/save', methods=['POST'])
def save_file():
    """
    Save content to a file (overwrites existing file).
    
    Request Body (JSON):
        {
            "path": "relative/path/to/file.txt",
            "content": "file content here"
        }
    
    Headers:
        X-Auth-Token: Authentication token (or use token in query string)
    
    Returns:
        JSON object with success message
    """
    try:
        verify_token()
        
        # Get JSON data
        data = request.get_json()
        if not data:
            return jsonify({'error': 'JSON body required'}), 400
        
        path = data.get('path')
        content = data.get('content')
        
        if not path:
            return jsonify({'error': 'Path is required'}), 400
        
        if content is None:
            return jsonify({'error': 'Content is required'}), 400
        
        # Normalize and secure the path
        file_path = normalize_path(path)
        
        # Ensure parent directory exists
        parent_dir = os.path.dirname(file_path)
        os.makedirs(parent_dir, exist_ok=True)
        
        # Write file
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
        except PermissionError:
            return jsonify({'error': 'Permission denied'}), 403
        
        return jsonify({
            'message': 'File saved successfully',
            'path': path
        })
    
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@app.route('/api/restart', methods=['POST'])
def restart_server():
    """
    Restart the server using sudo reboot.
    
    Note: Requires sudoers configuration:
        username ALL=NOPASSWD:/sbin/reboot,/sbin/shutdown
    
    Headers:
        X-Auth-Token: Authentication token (or use token in query string)
    
    Returns:
        JSON object with restart message
    """
    try:
        verify_token()
        
        # Execute reboot command
        # Using sudo reboot (assumes NOPASSWD is configured in sudoers)
        try:
            # Run in background so response can be sent before reboot
            subprocess.Popen(['sudo', '/sbin/reboot'], 
                           stdout=subprocess.PIPE, 
                           stderr=subprocess.PIPE)
        except Exception as e:
            return jsonify({'error': f'Failed to restart: {str(e)}'}), 500
        
        return jsonify({
            'message': 'Server restarting...'
        })
    
    except Exception as e:
        return jsonify({'error': f'Server error: {str(e)}'}), 500

# ============================================================================
# ERROR HANDLERS
# ============================================================================

@app.errorhandler(401)
def unauthorized(error):
    """Handle 401 Unauthorized errors."""
    return jsonify({'error': 'Unauthorized: Invalid or missing authentication token'}), 401

@app.errorhandler(404)
def not_found(error):
    """Handle 404 Not Found errors."""
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 Internal Server errors."""
    return jsonify({'error': 'Internal server error'}), 500

# ============================================================================
# INITIALIZATION
# ============================================================================

if __name__ == '__main__':
    # Ensure BASE_DIR exists
    ensure_base_dir()
    
    # Print configuration info
    print("=" * 60)
    print("Flask File Explorer Application")
    print("=" * 60)
    print(f"BASE_DIR: {BASE_DIR}")
    print(f"AUTH_TOKEN: {AUTH_TOKEN[:10]}... (first 10 chars)")
    print("=" * 60)
    print("\nStarting server on http://127.0.0.1:5000")
    print("Press Ctrl+C to stop\n")
    
    # Run Flask app
    # In production, use a proper WSGI server like gunicorn
    app.run(host='0.0.0.0', port=5000, debug=True)


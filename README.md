# Flask File Explorer Application

A secure web-based file explorer with editing capabilities, built with Flask.

## Features

- 📁 **File Tree Explorer**: Browse files and folders in a tree structure
- ✏️ **File Editor**: View and edit file contents
- 💾 **Save Files**: Save edited content back to the server
- 🔄 **Server Restart**: Restart the server via web interface
- 🔒 **Security**: Token-based authentication and path traversal protection

## Security Features

- Token-based authentication
- Path traversal attack prevention
- BASE_DIR restriction (operations limited to specified directory)
- File size limits for reading

## Prerequisites

- Python 3.7 or higher
- Ubuntu Linux
- Sudo access (for restart functionality)

## Installation

1. **Install Python dependencies:**
   ```bash
   pip3 install -r requirements.txt
   ```

2. **Configure sudoers (for restart functionality):**
   
   Edit sudoers file:
   ```bash
   sudo visudo
   ```
   
   Add this line (replace `username` with your actual username):
   ```
   username ALL=NOPASSWD:/sbin/reboot,/sbin/shutdown
   ```

3. **Set authentication token (optional):**
   
   You can set the token via environment variable:
   ```bash
   export AUTH_TOKEN="your-secret-token-here"
   ```
   
   Or edit `AUTH_TOKEN` in `app.py` directly.

4. **Update frontend token:**
   
   Edit `templates/index.html` and update the `AUTH_TOKEN` constant to match your backend token.

## Running the Application

1. **Start the Flask server:**
   ```bash
   python3 app.py
   ```

2. **Access the application:**
   
   Open your browser and navigate to:
   ```
   http://localhost:5000
   ```
   
   Or if accessing from another machine:
   ```
   http://your-server-ip:5000
   ```

## Configuration

### BASE_DIR

The base directory for file operations is set in `app.py`:
```python
BASE_DIR = os.path.expanduser("~/file_explorer_base")
```

Change this to your desired directory. The directory will be created automatically if it doesn't exist.

### Authentication Token

Default token is set in `app.py`. For production:
- Use environment variable: `export AUTH_TOKEN="your-token"`
- Update the token in `templates/index.html` to match

## API Endpoints

### GET /api/list
List files and folders in a directory.

**Query Parameters:**
- `path`: Relative path from BASE_DIR (optional)
- `token`: Authentication token

**Response:**
```json
{
  "folders": ["folder1", "folder2"],
  "files": ["file1.txt", "file2.txt"],
  "path": "relative/path"
}
```

### GET /api/read
Read file contents.

**Query Parameters:**
- `path`: Relative path to file
- `token`: Authentication token

**Response:**
```json
{
  "content": "file content here",
  "path": "relative/path/to/file.txt"
}
```

### POST /api/save
Save file content.

**Request Body:**
```json
{
  "path": "relative/path/to/file.txt",
  "content": "new file content"
}
```

**Headers:**
- `X-Auth-Token`: Authentication token

**Response:**
```json
{
  "message": "File saved successfully",
  "path": "relative/path/to/file.txt"
}
```

### POST /api/restart
Restart the server.

**Headers:**
- `X-Auth-Token`: Authentication token

**Response:**
```json
{
  "message": "Server restarting..."
}
```

## Production Deployment

For production, use a proper WSGI server:

```bash
pip3 install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

Or use systemd service for auto-start on boot.

## Security Notes

⚠️ **Important Security Considerations:**

1. **Change the default authentication token** before deploying
2. **Use HTTPS** in production (configure reverse proxy with SSL)
3. **Restrict network access** (firewall rules)
4. **Regular security updates** for Python and Flask
5. **Monitor logs** for suspicious activity
6. **Backup important files** before editing

## Troubleshooting

### Permission Denied Errors
- Ensure the user running Flask has read/write permissions to BASE_DIR
- Check file permissions: `chmod -R 755 ~/file_explorer_base`

### Restart Not Working
- Verify sudoers configuration: `sudo visudo -c`
- Test manually: `sudo /sbin/reboot`
- Check user has sudo privileges

### Token Authentication Failing
- Ensure token in `app.py` matches token in `templates/index.html`
- Check browser console for errors
- Verify token is being sent in requests

## License

This project is provided as-is for educational and development purposes.


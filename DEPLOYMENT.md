# TAC Semantic Mapping System - Deployment Guide

## Overview

This document provides detailed instructions for deploying the TAC Semantic Mapping System from GitHub, including first-time installation, configuration, and rollback procedures.

## Prerequisites

### System Requirements
- **Operating System**: Windows 10/11, macOS, or Linux
- **Python**: 3.8 or higher
- **Memory**: Minimum 4GB RAM (8GB recommended for semantic matching)
- **Disk Space**: Minimum 2GB free space (for application and model storage)
- **Network**: Internet connection required for initial model download

### Software Dependencies
- **Git**: For cloning the repository
- **pip**: Python package manager
- **Optional**: Virtual environment tool (e.g., venv, conda)

## Deployment Steps

### 1. Clone the Repository

```bash
# Clone the repository from GitHub
git clone https://github.com/your-username/tac-semantic-mapping.git

# Navigate to the project directory
cd tac-semantic-mapping
```

### 2. Create Virtual Environment (Recommended)

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate
```

### 3. Install Dependencies

```bash
# Install required packages
pip install --only-binary :all: -r requirements.txt

# Optional: Install python-Levenshtein for faster fuzzy matching
pip install python-Levenshtein
```

### 4. Configure Environment

#### 4.1 Create Necessary Directories

```bash
# Create required directories
mkdir -p uploads models "Update Knowledge Base log" "Upload and Process log"
```

#### 4.2 Update Configuration Settings

Edit `app.py` to update the following settings if needed:

- **Secret Key**: Change `app.secret_key` to a secure value
- **Token Expiration**: Adjust `TOKEN_EXPIRATION` if needed
- **User Credentials**: Update the `users` dictionary with your actual users

### 5. Initialize Master Dataset

1. Start the application temporarily to create the uploads directory structure
2. Navigate to `http://localhost:5000/admin`
3. Upload your master dataset (A.xlsx) containing reference data
4. The system will automatically preprocess the data and create embeddings

### 6. Start the Application

#### Development Mode

```bash
# Start the application in development mode
python app.py
```

#### Production Mode (Using Gunicorn)

```bash
# Install Gunicorn
pip install gunicorn

# Start the application with Gunicorn
# Replace `workers` with appropriate number for your server
gunicorn --workers 4 --bind 0.0.0.0:5000 app:app
```

### 7. Verify Deployment

1. Open a web browser and navigate to `http://localhost:5000`
2. Upload a test file (B.xlsx) to verify processing
3. Check that the result file is generated correctly with formatted scores
4. Test API endpoints using a tool like Postman or curl

## API Authentication

### Generate Access Token

```bash
# Example curl command to get access token
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "testuser1", "password": "maersktac901"}'
```

### Use Access Token

```bash
# Example curl command to use the API
curl -X POST http://localhost:5000/api/map \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -d '{"items": [{"MATERIAL_NAME": "MATERIAL_A", "SUB_MATERIAL_NAME": "PnP Destroy", "UOM": "EA"}]}'
```

## Configuration Management

### Environment Variables

The following environment variables can be set to configure the application:

| Variable | Description | Default |
|----------|-------------|---------|
| `FLASK_ENV` | Flask environment (development/production) | development |
| `FLASK_APP` | Flask application entry point | app.py |
| `SECRET_KEY` | Secret key for session management | your_secret_key_here |

### Master Dataset Configuration

- **File**: `uploads/A.xlsx`
- **Required Columns**: MATERIAL_NAME, SUB_MATERIAL_NAME, UOM, TRANSACTION_TYPE, IMLUI_Billable Date, IMLUI_Billable Qty, IMLUI_Document ID
- **Update Frequency**: As needed via admin interface

## Rollback Plan

### Version Control

The project uses Git for version control, allowing easy rollback to previous versions.

### Rollback Steps

#### 1. Identify Target Version

```bash
# View commit history
git log --oneline

# Example output:
# a1b2c3d (HEAD -> main) Add API authentication
# d4e5f6g Update Excel formatting
# 7h8i9j0 Initial deployment
```

#### 2. Rollback to Previous Version

```bash
# Rollback to specific commit
git checkout d4e5f6g

# OR rollback by number of commits
git reset --hard HEAD~1
```

#### 3. Reinstall Dependencies (if needed)

```bash
# Reinstall dependencies if they changed
pip install --only-binary :all: -r requirements.txt
```

#### 4. Restore Master Dataset

If the master dataset structure changed, restore the previous version:

```bash
# Restore from backup
cp backups/A.xlsx.old uploads/A.xlsx
```

#### 5. Restart the Application

```bash
# Restart the application
python app.py
# OR with Gunicorn
# gunicorn --workers 4 --bind 0.0.0.0:5000 app:app
```

### Rollback Testing

Before deploying to production, test the rollback procedure in a staging environment to ensure:
- Application starts successfully
- API endpoints function correctly
- Master dataset is properly loaded
- Semantic matching works as expected

## Backup Strategy

### Regular Backups

1. **Master Dataset**: Back up `uploads/A.xlsx` regularly
2. **Configuration**: Back up `app.py` if custom configurations are made
3. **Models**: Back up `models/` directory to avoid re-downloading
4. **Logs**: Archive logs periodically for audit purposes

### Backup Commands

```bash
# Create backup directory if it doesn't exist
mkdir -p backups

# Backup master dataset
cp uploads/A.xlsx backups/A.xlsx.$(date +%Y%m%d)

# Backup models directory
zip -r backups/models_$(date +%Y%m%d).zip models/

# Backup configuration
cp app.py backups/app.py.$(date +%Y%m%d)
```

## Monitoring

### Health Checks

Use the API health endpoint to monitor system status:

```bash
# Check system health
curl -X GET http://localhost:5000/api/health \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

### Log Monitoring

Monitor the following log files for issues:
- `Update Knowledge Base log/`: For master dataset processing
- `Upload and Process log/`: For transaction processing
- Console output: For real-time errors and warnings

## Troubleshooting

### Common Deployment Issues

| Issue | Symptom | Solution |
|-------|---------|----------|
| **Model download failure** | Semantic matching disabled | Check internet connection, try manual model download |
| **Memory error** | Application crashes during processing | Increase system RAM, reduce batch size |
| **Port already in use** | Application won't start | Change port in gunicorn command or kill existing process |
| **Permission denied** | Cannot write to directories | Check file permissions, run as appropriate user |
| **API authentication failure** | 401 errors | Verify token format, check user credentials |

### Debug Mode

To enable debug mode for troubleshooting:

```bash
# Set debug mode
export FLASK_ENV=development

# Start application
python app.py
```

## Scaling Considerations

### Horizontal Scaling

For high-volume deployments:
1. Use load balancer in front of multiple application instances
2. Share master dataset via network storage
3. Consider using a dedicated vector database for large datasets

### Performance Optimization

- **Model Caching**: Keep models loaded in memory
- **ANN Index**: Use Annoy index for faster semantic matching
- **Batch Processing**: Process multiple items simultaneously
- **Asynchronous Processing**: Consider Celery for background tasks

## Security Best Practices

- **API Authentication**: Use strong passwords and HTTPS in production
- **File Uploads**: Validate file types and sizes
- **Error Handling**: Don't expose detailed errors to users
- **Dependency Updates**: Regularly update dependencies to patch vulnerabilities
- **Environment Variables**: Use secure method for storing secrets

## Conclusion

This deployment guide provides a comprehensive framework for installing and maintaining the TAC Semantic Mapping System. Following these procedures will ensure a reliable deployment with minimal downtime and effective rollback capabilities.

For additional support, please refer to the project documentation or contact the development team.

---

*Last Updated: January 25, 2026*
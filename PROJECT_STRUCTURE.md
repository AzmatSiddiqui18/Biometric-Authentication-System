# Face Recognition System - Project Structure

## 📁 **Clean & Organized Folder Layout**

```
Face Recognition/
├── 📁 config/                 # Configuration files
│   └── incident_config.json   # Incident response settings
│
├── 📁 docs/                   # Documentation
│   └── SMTP_SETUP_GUIDE.md   # SMTP configuration guide
│
├── 📁 logs/                   # Log files and data
│   ├── face_auth.log         # Application logs
│   └── incidents.json        # Incident database
│
├── 📁 src/                    # Source code
│   ├── app.py                # Main Flask application
│   ├── incident_response.py  # Incident response system
│   └── Templates/            # HTML templates
│       └── index.html        # Main web interface
│
├── 📁 tests/                  # Test files
│   └── test_smtp.py         # SMTP testing script
│
├── 📁 uploads/                # User face images
├── 📁 temp/                   # Temporary files
├── 📁 .git/                   # Git repository
├── 📄 main.py                 # Application entry point
├── 📄 requirements.txt        # Python dependencies
├── 📄 README.md               # Project overview
└── 📄 PROJECT_STRUCTURE.md    # This file
```

## 🚀 **How to Run**

### **Option 1: Using main.py (Recommended)**
```bash
python main.py
```

### **Option 2: Direct from src directory**
```bash
cd src
python app.py
```

## 🔧 **Configuration**

- **Main Config**: `config/incident_config.json`
- **Logs**: `logs/` directory
- **Database**: `logs/incidents.json`

## 📊 **File Purposes**

### **Core Application**
- `main.py` - Entry point with proper path setup
- `src/app.py` - Main Flask application
- `src/incident_response.py` - Security incident system

### **Configuration & Data**
- `config/` - All configuration files
- `logs/` - Application logs and incident data
- `uploads/` - User face images storage

### **Documentation & Testing**
- `docs/` - Setup guides and documentation
- `tests/` - Testing scripts and utilities

## 🧹 **Cleanup Benefits**

✅ **Organized**: Logical grouping of related files  
✅ **Maintainable**: Easy to find and modify files  
✅ **Professional**: Industry-standard project structure  
✅ **Scalable**: Easy to add new features and modules  
✅ **Clear**: Obvious purpose for each directory  

## 🔄 **Migration Notes**

- **Old paths**: Updated to use relative paths from new structure
- **Log files**: Now centralized in `logs/` directory
- **Config files**: Organized in `config/` directory
- **Entry point**: New `main.py` for clean startup

## 📝 **Adding New Files**

- **New modules**: Place in `src/` directory
- **New configs**: Place in `config/` directory  
- **New tests**: Place in `tests/` directory
- **New docs**: Place in `docs/` directory
- **New logs**: Will automatically go to `logs/` directory

---

**Your project is now clean, organized, and professional! 🎉**

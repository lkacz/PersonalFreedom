# Building Personal Liberty for Distribution

This guide explains how to build Personal Liberty with **fully bundled AI** for distribution.

## 🎯 What Gets Bundled

The build process creates a **completely self-contained** application with:
- ✅ PyTorch with CUDA support (~200MB)
- ✅ Transformers library with models (~150MB)
- ✅ Sentence-Transformers (~80MB)
- ✅ All productivity AI features
- ✅ GPU auto-detection
- ✅ Zero external dependencies

**Users get**: A single executable/installer that works immediately. No Python, no pip, nothing else needed!

## 📦 Two Distribution Methods

### Method 1: Portable Package (Recommended for Quick Testing)
Just the executables and docs in a folder - extract and run.

### Method 2: Windows Installer (Recommended for Release)
Professional installer with Start menu, shortcuts, autostart option.

## 🛠️ Prerequisites

### For Building Executables:
- Python 3.10+ with the runtime and build dependencies installed:
  ```bash
  pip install -r requirements.txt
  pip install pyinstaller
  ```
  > Note: The heavy ML libraries (torch, transformers, sentence-transformers)
  > were removed in v5.0.0 — the app now uses lightweight pattern analysis and
  > these are explicitly excluded from the PyInstaller bundle. Do not install them.

- The first Windows build downloads two pinned Piper voice models (about 184 MB total) and verifies their checksums. For an offline build, run `python tools/prepare_voice_models.py` while connected, then keep the verified files in `voices/`.

### For Building Installer (Optional):
- [Inno Setup 6.0+](https://jrsoftware.org/isinfo.php) (free)

## 🚀 Quick Start: Build Everything

### Option A: Build Both Package AND Installer
```bash
build_all.bat
```

This creates:
1. `dist\PersonalLiberty_Package\` - Portable version
2. `installer_output\PersonalLiberty_Setup_v6.0.43.exe` - Windows installer

### Option B: Build Just the Executables
```bash
build.bat
```

This creates:
- `dist\PersonalLiberty.exe` - Main application
- `dist\PersonalLiberty_Package\` - Complete package folder

### Option C: Build Just the Installer
```bash
build_installer.bat
```

Requirements: Must run `build.bat` first + Inno Setup installed

## 📝 Build Process Details

### Step 1: Build Executables (`build.bat`)
```bash
.\build.bat
```

**What it does:**
- Bundles Python interpreter
- Collects PyTorch, Transformers, and all dependencies
- Creates the main executable:
  - `PersonalLiberty.exe` - Full GUI with AI
- Creates distribution package folder

**Build time:** 5-10 minutes (collecting PyTorch libraries)  
**Output size:** ~500MB (includes all AI libraries)

### Step 2: Build Installer (`build_installer.bat`)
```bash
.\build_installer.bat
```

**What it does:**
- Uses Inno Setup to create Windows installer
- Packages both executables + documentation
- Adds Start menu shortcuts
- Includes uninstaller with data preservation option
- Creates autostart registry entries (optional)

**Build time:** 1-2 minutes  
**Output:** `installer_output\PersonalLiberty_Setup_v2.1.exe` (~500MB)

## 📤 Distribution Options

### Portable Package Distribution
1. Build: `.\build.bat`
2. Zip the folder: `dist\PersonalLiberty_Package\`
3. Upload zip file
4. Users: Extract and run `PersonalLiberty.exe`

### Installer Distribution
1. Build: `.\build_all.bat` (or `build.bat` then `build_installer.bat`)
2. Upload: `installer_output\PersonalLiberty_Setup_v2.1.exe`
3. Users: Download and run installer

## 🎨 What Users Experience

### First Launch (One-Time Setup):
```
1. User runs PersonalLiberty.exe
2. App detects GPU (NVIDIA/AMD/CPU)
3. Downloads AI models (~400MB) from HuggingFace
4. Caches models in %APPDATA%\huggingface
5. Ready to use! (~30 seconds total)
```

### Subsequent Launches:
```
1. Instant startup
2. All AI features work offline
3. GPU acceleration active (if available)
```

## 🔍 Troubleshooting

### Build fails with "module not found"
**Solution:** Install all dependencies first:
```bash
pip install -r requirements_ai.txt
```

### PyInstaller collects too much
**Solution:** This is expected. PyTorch is large (~200MB). The `--collect-all` flags ensure all necessary components are included.

### Inno Setup not found
**Solution:** Install from https://jrsoftware.org/isinfo.php  
Default path: `C:\Program Files (x86)\Inno Setup 6\`

### Executable is very large (~500MB)
**Solution:** This is correct! It includes:
- Python runtime (~50MB)
- PyTorch with CUDA (~200MB)
- Transformers library (~150MB)
- Other dependencies (~100MB)

This ensures users need NOTHING else installed.

## 📊 Build Output Summary

| File | Size | Description |
|------|------|-------------|
| `PersonalLiberty.exe` | ~500MB | Main app with bundled AI |
| `PersonalLiberty_Setup.exe` | ~500MB | Windows installer |

## 🎁 What Makes This Special

**Traditional approach:**
- Distribute small .exe (~5MB)
- Users install Python
- Users run: `pip install -r requirements.txt` (downloads 1-2GB)
- Multiple failure points

**Our approach:**
- Distribute complete .exe (~500MB)
- Users run it
- First launch downloads AI models (~400MB)
- Single failure point, simpler troubleshooting

**Benefits:**
- ✅ No Python knowledge required
- ✅ No command line needed
- ✅ Works on any Windows machine
- ✅ Guaranteed dependency versions
- ✅ Professional user experience

## 📚 Additional Resources

- [Inno Setup Documentation](https://jrsoftware.org/ishelp/)
- [PyInstaller Manual](https://pyinstaller.org/en/stable/)
- [GitHub Releases Guide](https://docs.github.com/en/repositories/releasing-projects-on-github)

## 🚀 Creating a GitHub Release

After building:

```bash
# 1. Create a new release on GitHub
# 2. Upload these files:
#    - PersonalLiberty_Setup_v2.1.exe (Windows installer)
#    - PersonalLiberty_Package.zip (Portable version)
# 3. Add release notes describing features
```

---

**Ready to distribute!** Users get a professional, self-contained application with cutting-edge AI features that just works. 🎉

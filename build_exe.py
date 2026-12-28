import os
import subprocess
import sys

def build():
    print("Preparing to build Drayple Tasks EXE...")
    
    # Define assets to include
    # Format: "source;destination" (Windows)
    assets = [
        "test.html;.",
        "splash.html;.",
        "qwebchannel.js;.",
        "icons;icons"
    ]
    
    cmd = [
        "pyinstaller",
        "--noconsole",
        "--onefile",
        "--name", "Drayple Tasks",
        "--clean"
    ]
    
    for asset in assets:
        cmd.extend(["--add-data", asset])
    
    cmd.append("main.py")
    
    print(f"Running command: {' '.join(cmd)}")
    
    try:
        subprocess.run(cmd, check=True)
        print("\nBuild successful! You can find the EXE in the 'dist' folder.")
    except subprocess.CalledProcessError:
        print("\nError: Build failed. Make sure PyInstaller is installed (pip install pyinstaller).")
    except FileNotFoundError:
        print("\nError: PyInstaller not found. Please run 'pip install pyinstaller'.")

if __name__ == "__main__":
    build()

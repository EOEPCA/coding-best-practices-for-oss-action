import os

if __name__ == "__main__":
    # Rule discovery imports every module in this package. Keep this scratch
    # script from walking and printing the working directory during discovery.
    directory_layout = []
    PATHS_TO_IGNORE = [".git", ".github", ".gitignore", ".gitattributes", ".gitmodules", "node_modules", "venv", "__pycache__"]
    for root, dirs, files in os.walk("."):
        dirs[:] = [directory for directory in dirs if directory not in PATHS_TO_IGNORE]
        directory_layout.extend(
            os.path.join(root, filename)
            for filename in files
            if filename not in PATHS_TO_IGNORE
        )
    print(directory_layout)

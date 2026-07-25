"""
Local Filesystem Connector
===========================
MCP tool for browsing, analyzing, and inspecting local files and directories.

Supported file formats for analysis:
- Text/Code: .py, .js, .ts, .java, .c, .cpp, .html, .css, .json, .yaml, .yml,
              .xml, .md, .txt, .sh, .bat, .sql, .r, .go, .rs, .rb, .php, .toml,
              .ini, .cfg, .env, .csv, .log
- Notebooks: .ipynb
- Documents: .pdf, .docx
- Images:    .png, .jpg, .jpeg, .gif, .bmp, .webp

Excluded directories (auto-skipped during listing/analysis):
  venv, .venv, node_modules, __pycache__, .git, .idea, .vscode,
  dist, build, .next, .cache, .tox, .mypy_cache, .pytest_cache, egg-info
"""

import os
import json
import base64
from pathlib import Path
from datetime import datetime


# =============================================================
# Configuration
# =============================================================

# Directories to always skip
SKIP_DIRS = {
    "venv", ".venv", "env", ".env", "node_modules", "__pycache__",
    ".git", ".hg", ".svn", ".idea", ".vscode", ".vs",
    "dist", "build", ".next", ".nuxt", ".cache", ".tox",
    ".mypy_cache", ".pytest_cache", ".ruff_cache",
    "site-packages", ".eggs", "htmlcov",
    ".terraform", ".gradle", "target",
}

# File extensions we skip
SKIP_EXTENSIONS = {
    ".pyc", ".pyo", ".class", ".o", ".obj", ".exe", ".dll", ".so",
    ".dylib", ".bin", ".dat", ".db", ".sqlite", ".sqlite3",
    ".mp4", ".avi", ".mov", ".mkv", ".wmv", ".flv",  # No video
    ".mp3", ".wav", ".flac", ".aac", ".ogg",          # No audio
    ".zip", ".tar", ".gz", ".rar", ".7z", ".bz2",
    ".whl", ".egg",
}

# Text/code extensions we can read directly
TEXT_EXTENSIONS = {
    ".py", ".js", ".ts", ".tsx", ".jsx", ".java", ".c", ".cpp", ".h",
    ".hpp", ".cs", ".html", ".htm", ".css", ".scss", ".sass", ".less",
    ".json", ".yaml", ".yml", ".xml", ".md", ".txt", ".rst",
    ".sh", ".bash", ".bat", ".cmd", ".ps1",
    ".sql", ".r", ".go", ".rs", ".rb", ".php", ".swift", ".kt",
    ".toml", ".ini", ".cfg", ".conf", ".env", ".gitignore",
    ".csv", ".tsv", ".log", ".dockerfile", ".makefile",
    ".gradle", ".properties",
}

# Image extensions
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".ico", ".svg"}

# Max file size to read (5 MB)
MAX_READ_SIZE = 5 * 1024 * 1024


# =============================================================
# Helper: Format file size
# =============================================================

def format_size(size_bytes):
    """Convert bytes to human-readable format."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 ** 2:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 ** 3:
        return f"{size_bytes / (1024 ** 2):.1f} MB"
    else:
        return f"{size_bytes / (1024 ** 3):.2f} GB"


def should_skip_dir(dirname):
    """Check if a directory should be skipped."""
    lower = dirname.lower()
    if lower in SKIP_DIRS:
        return True
    # Skip dirs ending with .egg-info
    if lower.endswith(".egg-info"):
        return True
    return False


def should_skip_file(filename):
    """Check if a file should be skipped based on extension."""
    ext = Path(filename).suffix.lower()
    return ext in SKIP_EXTENSIONS


# =============================================================
# LocalFSConnector Class
# =============================================================

class LocalFSConnector:
    """Connector for local filesystem operations."""

    # ---------------------------------------------------------
    # Get User Folder Paths
    # ---------------------------------------------------------

    def get_user_folders(self):
        """Return the correct paths for common user folders on this Windows machine."""
        home = Path.home()
        return {
            "os": "Windows",
            "home": str(home),
            "desktop": str(home / "Desktop"),
            "downloads": str(home / "Downloads"),
            "documents": str(home / "Documents"),
            "pictures": str(home / "Pictures"),
            "videos": str(home / "Videos"),
            "music": str(home / "Music"),
        }

    # ---------------------------------------------------------
    # List Directory
    # ---------------------------------------------------------

    def list_directory(self, directory_path, show_hidden=False, max_depth=1):
        """
        List files and folders in a directory.

        Args:
            directory_path: Absolute path to the directory.
            show_hidden: If True, include hidden files/folders (starting with .).
            max_depth: How deep to recurse (1 = top level only, 2 = one level deeper, etc.)

        Returns:
            Dictionary with directory info, folders list, and files list.
        """
        path = Path(directory_path)

        if not path.exists():
            return {"error": f"Path does not exist: {directory_path}"}
        if not path.is_dir():
            return {"error": f"Not a directory: {directory_path}"}

        result = {
            "directory": str(path.resolve()),
            "folders": [],
            "files": [],
            "summary": {}
        }

        self._list_recursive(path, result, show_hidden, max_depth, current_depth=1)

        # Build summary
        total_size = sum(f["size_bytes"] for f in result["files"])
        result["summary"] = {
            "total_folders": len(result["folders"]),
            "total_files": len(result["files"]),
            "total_size": format_size(total_size),
            "total_size_bytes": total_size
        }

        return result

    def _list_recursive(self, path, result, show_hidden, max_depth, current_depth):
        """Recursively list directory contents."""
        try:
            entries = sorted(path.iterdir(), key=lambda e: (not e.is_dir(), e.name.lower()))
        except PermissionError:
            return

        for entry in entries:
            name = entry.name

            # Skip hidden files/folders
            if not show_hidden and name.startswith("."):
                if name not in (".env",):  # Allow .env files
                    continue

            if entry.is_dir():
                if should_skip_dir(name):
                    continue

                relative = str(entry.relative_to(result["directory"]))
                result["folders"].append({
                    "name": name,
                    "path": str(entry.resolve()),
                    "relative_path": relative
                })

                if current_depth < max_depth:
                    self._list_recursive(entry, result, show_hidden, max_depth, current_depth + 1)

            elif entry.is_file():
                if should_skip_file(name):
                    continue

                try:
                    stat = entry.stat()
                    ext = entry.suffix.lower()

                    file_info = {
                        "name": name,
                        "path": str(entry.resolve()),
                        "relative_path": str(entry.relative_to(result["directory"])),
                        "extension": ext,
                        "size": format_size(stat.st_size),
                        "size_bytes": stat.st_size,
                        "modified": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
                    }

                    # Tag the file type
                    if ext in TEXT_EXTENSIONS:
                        file_info["type"] = "text"
                    elif ext == ".ipynb":
                        file_info["type"] = "notebook"
                    elif ext == ".pdf":
                        file_info["type"] = "pdf"
                    elif ext == ".docx":
                        file_info["type"] = "document"
                    elif ext in IMAGE_EXTENSIONS:
                        file_info["type"] = "image"
                    else:
                        file_info["type"] = "other"

                    result["files"].append(file_info)

                except (PermissionError, OSError):
                    pass

    # ---------------------------------------------------------
    # Get Directory Size
    # ---------------------------------------------------------

    def get_directory_size(self, directory_path, include_hidden=False):
        """
        Calculate total size of all files in a directory (recursively).

        Args:
            directory_path: Absolute path to the directory.
            include_hidden: If True, include hidden files in the count.

        Returns:
            Dictionary with total size, file count, and breakdown by extension.
        """
        path = Path(directory_path)

        if not path.exists():
            return {"error": f"Path does not exist: {directory_path}"}
        if not path.is_dir():
            return {"error": f"Not a directory: {directory_path}"}

        total_size = 0
        file_count = 0
        size_by_extension = {}

        for root, dirs, files in os.walk(path):
            # Filter out skipped directories
            dirs[:] = [d for d in dirs if not should_skip_dir(d)]

            if not include_hidden:
                dirs[:] = [d for d in dirs if not d.startswith(".") or d == ".env"]
                files = [f for f in files if not f.startswith(".")]

            for filename in files:
                filepath = Path(root) / filename
                try:
                    size = filepath.stat().st_size
                    total_size += size
                    file_count += 1

                    ext = filepath.suffix.lower() or "(no extension)"
                    if ext not in size_by_extension:
                        size_by_extension[ext] = {"count": 0, "size_bytes": 0}
                    size_by_extension[ext]["count"] += 1
                    size_by_extension[ext]["size_bytes"] += size
                except (PermissionError, OSError):
                    pass

        # Sort by size descending
        sorted_extensions = dict(
            sorted(
                size_by_extension.items(),
                key=lambda x: x[1]["size_bytes"],
                reverse=True
            )
        )

        # Add human-readable sizes
        for ext_info in sorted_extensions.values():
            ext_info["size"] = format_size(ext_info["size_bytes"])

        return {
            "directory": str(path.resolve()),
            "total_size": format_size(total_size),
            "total_size_bytes": total_size,
            "total_files": file_count,
            "breakdown_by_extension": sorted_extensions
        }

    # ---------------------------------------------------------
    # Analyze File
    # ---------------------------------------------------------

    def analyze_file(self, file_path):
        """
        Analyze a single file and return its contents/metadata.

        Supports: text/code files, .ipynb notebooks, .pdf, .docx, and images.

        Args:
            file_path: Absolute path to the file.

        Returns:
            Dictionary with file info and content.
        """
        path = Path(file_path)

        if not path.exists():
            return {"error": f"File does not exist: {file_path}"}
        if not path.is_file():
            return {"error": f"Not a file: {file_path}"}

        stat = path.stat()
        ext = path.suffix.lower()

        file_info = {
            "name": path.name,
            "path": str(path.resolve()),
            "extension": ext,
            "size": format_size(stat.st_size),
            "size_bytes": stat.st_size,
            "modified": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
            "created": datetime.fromtimestamp(stat.st_ctime).strftime("%Y-%m-%d %H:%M:%S"),
        }

        # Route to the correct analyzer
        if ext in TEXT_EXTENSIONS:
            return self._analyze_text_file(path, file_info)
        elif ext == ".ipynb":
            return self._analyze_notebook(path, file_info)
        elif ext == ".pdf":
            return self._analyze_pdf(path, file_info)
        elif ext == ".docx":
            return self._analyze_docx(path, file_info)
        elif ext in IMAGE_EXTENSIONS:
            return self._analyze_image(path, file_info)
        else:
            file_info["type"] = "unsupported"
            file_info["message"] = f"File type '{ext}' is not supported for content analysis."
            return file_info

    def _analyze_text_file(self, path, file_info):
        """Read and analyze a text/code file."""
        file_info["type"] = "text"

        if path.stat().st_size > MAX_READ_SIZE:
            file_info["warning"] = f"File is too large ({file_info['size']}). Showing first 5 MB."

        try:
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read(MAX_READ_SIZE)

            lines = content.split("\n")
            file_info["total_lines"] = len(lines)
            file_info["content"] = content

            # Extra stats for code files
            non_empty = [l for l in lines if l.strip()]
            file_info["non_empty_lines"] = len(non_empty)

        except Exception as e:
            file_info["error"] = f"Could not read file: {str(e)}"

        return file_info

    def _analyze_notebook(self, path, file_info):
        """Analyze a Jupyter notebook (.ipynb) file."""
        file_info["type"] = "notebook"

        try:
            with open(path, "r", encoding="utf-8") as f:
                notebook = json.load(f)

            cells = notebook.get("cells", [])
            file_info["total_cells"] = len(cells)

            # Count cell types
            cell_types = {}
            for cell in cells:
                ct = cell.get("cell_type", "unknown")
                cell_types[ct] = cell_types.get(ct, 0) + 1
            file_info["cell_types"] = cell_types

            # Extract kernel info
            kernel = notebook.get("metadata", {}).get("kernelspec", {})
            if kernel:
                file_info["kernel"] = kernel.get("display_name", kernel.get("name", "unknown"))

            # Extract cell contents
            extracted_cells = []
            for i, cell in enumerate(cells):
                cell_data = {
                    "cell_number": i + 1,
                    "cell_type": cell.get("cell_type", "unknown"),
                    "source": "".join(cell.get("source", []))
                }

                # Include outputs for code cells
                if cell.get("cell_type") == "code":
                    outputs = cell.get("outputs", [])
                    output_texts = []
                    for output in outputs:
                        if "text" in output:
                            output_texts.append("".join(output["text"]))
                        elif "data" in output:
                            if "text/plain" in output["data"]:
                                output_texts.append("".join(output["data"]["text/plain"]))
                    if output_texts:
                        cell_data["output"] = "\n".join(output_texts)

                extracted_cells.append(cell_data)

            file_info["cells"] = extracted_cells

        except json.JSONDecodeError:
            file_info["error"] = "Invalid notebook format (not valid JSON)."
        except Exception as e:
            file_info["error"] = f"Could not read notebook: {str(e)}"

        return file_info

    def _analyze_pdf(self, path, file_info):
        """Analyze a PDF file and extract text."""
        file_info["type"] = "pdf"

        try:
            import fitz  # PyMuPDF

            doc = fitz.open(str(path))
            file_info["total_pages"] = len(doc)

            pages = []
            full_text = ""
            for i, page in enumerate(doc):
                text = page.get_text()
                full_text += text
                pages.append({
                    "page_number": i + 1,
                    "text": text.strip()
                })

            file_info["pages"] = pages
            file_info["total_characters"] = len(full_text)
            doc.close()

        except ImportError:
            file_info["error"] = "PyMuPDF (fitz) is not installed. Run: pip install PyMuPDF"
        except Exception as e:
            file_info["error"] = f"Could not read PDF: {str(e)}"

        return file_info

    def _analyze_docx(self, path, file_info):
        """Analyze a DOCX file and extract text."""
        file_info["type"] = "document"

        try:
            from docx import Document

            doc = Document(str(path))

            paragraphs = []
            full_text = ""
            for para in doc.paragraphs:
                text = para.text.strip()
                if text:
                    paragraphs.append({
                        "style": para.style.name if para.style else "Normal",
                        "text": text
                    })
                    full_text += text + "\n"

            file_info["total_paragraphs"] = len(paragraphs)
            file_info["paragraphs"] = paragraphs
            file_info["total_characters"] = len(full_text)

            # Extract tables if any
            tables_data = []
            for t_idx, table in enumerate(doc.tables):
                rows = []
                for row in table.rows:
                    rows.append([cell.text.strip() for cell in row.cells])
                tables_data.append({
                    "table_number": t_idx + 1,
                    "rows": len(rows),
                    "data": rows
                })

            if tables_data:
                file_info["tables"] = tables_data

        except ImportError:
            file_info["error"] = "python-docx is not installed. Run: pip install python-docx"
        except Exception as e:
            file_info["error"] = f"Could not read DOCX: {str(e)}"

        return file_info

    def _analyze_image(self, path, file_info):
        """Analyze an image file and return metadata."""
        file_info["type"] = "image"

        try:
            from PIL import Image

            img = Image.open(str(path))
            file_info["width"] = img.width
            file_info["height"] = img.height
            file_info["resolution"] = f"{img.width}x{img.height}"
            file_info["mode"] = img.mode  # RGB, RGBA, L, etc.
            file_info["format"] = img.format

            # EXIF data if available
            exif = img.getexif()
            if exif:
                exif_data = {}
                for tag_id, value in exif.items():
                    try:
                        from PIL.ExifTags import TAGS
                        tag_name = TAGS.get(tag_id, tag_id)
                        exif_data[str(tag_name)] = str(value)
                    except Exception:
                        pass
                if exif_data:
                    file_info["exif"] = exif_data

            img.close()

        except ImportError:
            file_info["error"] = "Pillow is not installed. Run: pip install Pillow"
        except Exception as e:
            file_info["error"] = f"Could not analyze image: {str(e)}"

        return file_info

    # ---------------------------------------------------------
    # Analyze Directory
    # ---------------------------------------------------------

    def analyze_directory(self, directory_path, max_files=20):
        """
        Analyze an entire directory: list important files and provide a summary.
        Automatically skips junk directories (venv, node_modules, __pycache__, etc.)
        and only analyzes important/relevant files.

        Args:
            directory_path: Absolute path to the directory.
            max_files: Maximum number of files to analyze in detail (default 20).

        Returns:
            Dictionary with directory overview and file analyses.
        """
        path = Path(directory_path)

        if not path.exists():
            return {"error": f"Path does not exist: {directory_path}"}
        if not path.is_dir():
            return {"error": f"Not a directory: {directory_path}"}

        # First, list the directory
        listing = self.list_directory(directory_path, show_hidden=False, max_depth=3)

        if "error" in listing:
            return listing

        # Filter to only important/analyzable files
        important_files = []
        for f in listing["files"]:
            ext = f["extension"]
            if ext in TEXT_EXTENSIONS or ext == ".ipynb" or ext == ".pdf" or ext == ".docx":
                important_files.append(f)

        # Sort by size (largest first) and limit
        important_files.sort(key=lambda x: x["size_bytes"], reverse=True)
        files_to_analyze = important_files[:max_files]

        # Analyze each file
        analyses = []
        for f in files_to_analyze:
            analysis = self.analyze_file(f["path"])
            # For directory analysis, truncate long content to keep response manageable
            if "content" in analysis and len(analysis["content"]) > 2000:
                analysis["content"] = analysis["content"][:2000] + "\n... (truncated)"
            analyses.append(analysis)

        return {
            "directory": str(path.resolve()),
            "summary": listing["summary"],
            "skipped_directories": list(SKIP_DIRS),
            "total_important_files": len(important_files),
            "analyzed_files_count": len(analyses),
            "analyzed_files": analyses
        }

    # ---------------------------------------------------------
    # Search Files
    # ---------------------------------------------------------

    def search_files(self, directory_path, query, search_content=False, max_results=20):
        """
        Search for files by name or content in a directory.

        Args:
            directory_path: Absolute path to the directory.
            query: Search term (case-insensitive).
            search_content: If True, also search inside file contents (text files only).
            max_results: Maximum number of results to return.

        Returns:
            List of matching files with match details.
        """
        path = Path(directory_path)

        if not path.exists():
            return {"error": f"Path does not exist: {directory_path}"}
        if not path.is_dir():
            return {"error": f"Not a directory: {directory_path}"}

        query_lower = query.lower()
        results = []

        for root, dirs, files in os.walk(path):
            # Filter out skipped directories
            dirs[:] = [d for d in dirs if not should_skip_dir(d) and not d.startswith(".")]

            for filename in files:
                if len(results) >= max_results:
                    break

                if should_skip_file(filename):
                    continue

                filepath = Path(root) / filename

                # Check filename match
                if query_lower in filename.lower():
                    try:
                        stat = filepath.stat()
                        results.append({
                            "name": filename,
                            "path": str(filepath.resolve()),
                            "size": format_size(stat.st_size),
                            "match_type": "filename"
                        })
                        continue
                    except (PermissionError, OSError):
                        continue

                # Check content match (text files only)
                if search_content:
                    ext = filepath.suffix.lower()
                    if ext in TEXT_EXTENSIONS and filepath.stat().st_size < MAX_READ_SIZE:
                        try:
                            with open(filepath, "r", encoding="utf-8", errors="replace") as f:
                                content = f.read()
                            if query_lower in content.lower():
                                # Find the matching line
                                lines = content.split("\n")
                                matching_lines = []
                                for line_num, line in enumerate(lines, 1):
                                    if query_lower in line.lower():
                                        matching_lines.append({
                                            "line_number": line_num,
                                            "line": line.strip()[:200]
                                        })
                                        if len(matching_lines) >= 3:
                                            break

                                results.append({
                                    "name": filename,
                                    "path": str(filepath.resolve()),
                                    "size": format_size(filepath.stat().st_size),
                                    "match_type": "content",
                                    "matching_lines": matching_lines
                                })
                        except (PermissionError, OSError):
                            pass

            if len(results) >= max_results:
                break

        return {
            "directory": str(path.resolve()),
            "query": query,
            "search_content": search_content,
            "total_results": len(results),
            "results": results
        }

    # ---------------------------------------------------------
    # Write / Create File
    # ---------------------------------------------------------

    def write_file(self, file_path: str, content: str):
        """
        Create a new file or overwrite an existing file with the given content.
        Parent directories are created automatically if they don't exist.
        """
        try:
            path = Path(file_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
            return {
                "status": "success",
                "message": f"File written successfully.",
                "path": str(path.resolve()),
                "size": format_size(path.stat().st_size)
            }
        except Exception as e:
            return {"error": f"Failed to write file: {str(e)}"}

    # ---------------------------------------------------------
    # Edit / Replace Text in File
    # ---------------------------------------------------------

    def edit_file(self, file_path: str, find_text: str, replace_text: str):
        """
        Find and replace text inside an existing file.
        Replaces ALL occurrences of find_text with replace_text.
        """
        try:
            path = Path(file_path)
            if not path.exists():
                return {"error": f"File not found: {file_path}"}

            original = path.read_text(encoding="utf-8")

            if find_text not in original:
                return {"error": f"Text '{find_text[:50]}...' not found in the file."}

            count = original.count(find_text)
            updated = original.replace(find_text, replace_text)
            path.write_text(updated, encoding="utf-8")

            return {
                "status": "success",
                "message": f"Replaced {count} occurrence(s) successfully.",
                "path": str(path.resolve())
            }
        except Exception as e:
            return {"error": f"Failed to edit file: {str(e)}"}

    # ---------------------------------------------------------
    # Append to File
    # ---------------------------------------------------------

    def append_to_file(self, file_path: str, content: str):
        """
        Append content to the end of an existing file.
        Creates the file if it doesn't exist.
        """
        try:
            path = Path(file_path)
            path.parent.mkdir(parents=True, exist_ok=True)

            with open(path, "a", encoding="utf-8") as f:
                f.write(content)

            return {
                "status": "success",
                "message": "Content appended successfully.",
                "path": str(path.resolve())
            }
        except Exception as e:
            return {"error": f"Failed to append to file: {str(e)}"}

    # ---------------------------------------------------------
    # Rename File or Folder
    # ---------------------------------------------------------

    def rename_file(self, file_path: str, new_name: str):
        """
        Rename a file or folder. Only changes the name, keeps it in the same directory.
        """
        try:
            path = Path(file_path)
            if not path.exists():
                return {"error": f"Path not found: {file_path}"}

            new_path = path.parent / new_name

            if new_path.exists():
                return {"error": f"A file or folder named '{new_name}' already exists in that location."}

            path.rename(new_path)
            return {
                "status": "success",
                "message": f"Renamed to '{new_name}' successfully.",
                "old_path": str(path),
                "new_path": str(new_path.resolve())
            }
        except Exception as e:
            return {"error": f"Failed to rename: {str(e)}"}

    # ---------------------------------------------------------
    # Move File or Folder
    # ---------------------------------------------------------

    def move_file(self, source_path: str, destination_path: str):
        """
        Move a file or folder to a new location.
        If destination is a directory, the file is moved into it.
        If destination doesn't exist, it's treated as the new full path.
        """
        import shutil
        try:
            src = Path(source_path)
            if not src.exists():
                return {"error": f"Source not found: {source_path}"}

            dest = Path(destination_path)

            # If destination is an existing directory, move into it
            if dest.is_dir():
                final = dest / src.name
            else:
                dest.parent.mkdir(parents=True, exist_ok=True)
                final = dest

            shutil.move(str(src), str(final))

            return {
                "status": "success",
                "message": "Moved successfully.",
                "from": str(src),
                "to": str(final.resolve())
            }
        except Exception as e:
            return {"error": f"Failed to move: {str(e)}"}

    # ---------------------------------------------------------
    # Delete File or Folder
    # ---------------------------------------------------------

    def delete_file(self, file_path: str):
        """
        Delete a file or an empty folder.
        For non-empty folders, use delete_folder.
        """
        try:
            path = Path(file_path)
            if not path.exists():
                return {"error": f"Path not found: {file_path}"}

            if path.is_file():
                size = path.stat().st_size
                path.unlink()
                return {
                    "status": "success",
                    "message": f"File deleted.",
                    "path": str(path),
                    "freed": format_size(size)
                }
            elif path.is_dir():
                import shutil
                # Count contents for reporting
                file_count = sum(1 for _ in path.rglob("*") if _.is_file())
                shutil.rmtree(path)
                return {
                    "status": "success",
                    "message": f"Folder and all its contents deleted.",
                    "path": str(path),
                    "files_removed": file_count
                }
        except Exception as e:
            return {"error": f"Failed to delete: {str(e)}"}


# =============================================================
# Testing
# =============================================================

if __name__ == "__main__":
    fs = LocalFSConnector()

    # Test: List directory
    print("=== List Directory ===")
    result = fs.list_directory(r"C:\unified-mcp", max_depth=1)
    print(f"Folders: {result['summary']['total_folders']}")
    print(f"Files: {result['summary']['total_files']}")
    print(f"Total Size: {result['summary']['total_size']}")
    print()

    # Test: Get directory size
    print("=== Directory Size ===")
    size = fs.get_directory_size(r"C:\unified-mcp")
    print(f"Total Size: {size['total_size']}")
    print(f"Total Files: {size['total_files']}")
    print()

    # Test: Analyze a file
    print("=== Analyze File ===")
    analysis = fs.analyze_file(r"C:\unified-mcp\server.py")
    print(f"File: {analysis['name']}")
    print(f"Size: {analysis['size']}")
    print(f"Lines: {analysis.get('total_lines', 'N/A')}")

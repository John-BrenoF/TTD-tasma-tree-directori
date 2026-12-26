use pyo3::exceptions::{
    PyFileNotFoundError, PyNotADirectoryError, PyOSError, PyPermissionError, PyValueError,
};
use pyo3::prelude::*;
use std::ffi::{OsStr, OsString};
use std::fs::{self, DirEntry};
use std::io;
use std::path::{Path, PathBuf};

const IGNORED_DIRECTORIES: &[&str] = &[
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".tox",
    ".nox",
    ".venv",
    "venv",
    "env",
    ".env",
    "virtualenv",
    "build",
    "dist",
    ".eggs",
    "target",
    "node_modules",
    ".next",
    ".nuxt",
    ".output",
    ".parcel-cache",
    ".turbo",
    ".gradle",
    ".idea",
    ".vscode",
    ".vs",
    ".git",
    ".svn",
    ".hg",
    "out",
    "bin",
    "obj",
    "coverage",
    ".coverage",
    "htmlcov",
    "__snapshots__",
];

const IGNORED_FILE_SUFFIXES: &[&str] = &[
    ".pyc",
    ".pyo",
    ".pyd",
    ".so",
    ".dylib",
    ".dll",
    ".exe",
    ".o",
    ".a",
    ".obj",
    ".lib",
    ".class",
    ".jar",
    ".war",
    ".ear",
    ".whl",
    ".bak",
    ".swp",
    ".swo",
    ".tmp",
    ".temp",
    ".log",
    ".DS_Store",
];

pub fn scan_tree(path: &str, ignore_residuais: bool) -> PyResult<Vec<(String, usize, bool)>> {
    if path.is_empty() {
        return Err(PyValueError::new_err("path must not be empty"));
    }

    let root = PathBuf::from(path);
    let metadata = fs::symlink_metadata(&root).map_err(|error| python_io_error(&root, error))?;
    if metadata.file_type().is_symlink() {
        return Err(PyValueError::new_err(format!(
            "symbolic links are not supported: {}",
            root.display()
        )));
    }
    if !metadata.is_dir() {
        return Err(PyNotADirectoryError::new_err(format!(
            "not a directory: {}",
            root.display()
        )));
    }

    let root_name = display_name(&root)?;
    let root_is_residual = root
        .file_name()
        .map(|name| is_ignored(name, true))
        .unwrap_or(false);
    let effective_ignore = ignore_residuais && !root_is_residual;
    let mut entries = vec![(root_name, 0_usize, true)];
    walk_directory(&root, effective_ignore, &mut entries)?;
    Ok(entries)
}

#[derive(Clone)]
struct Child {
    path: PathBuf,
    name: OsString,
    is_directory: bool,
}

struct Frame {
    children: Vec<Child>,
    index: usize,
    depth: usize,
}

fn read_frame(directory: &Path, depth: usize, ignore_residuais: bool) -> PyResult<Frame> {
    let read_directory =
        fs::read_dir(directory).map_err(|error| python_io_error(directory, error))?;
    let mut sorted_children: Vec<DirEntry> = Vec::new();

    for child in read_directory {
        sorted_children.push(child.map_err(|error| python_io_error(directory, error))?);
    }

    sorted_children.sort_by_key(|child| child.file_name());
    let mut children = Vec::with_capacity(sorted_children.len());

    for child in sorted_children {
        let child_path = child.path();
        let metadata = child
            .metadata()
            .map_err(|error| python_io_error(&child_path, error))?;
        let is_directory = metadata.is_dir();
        let name = child.file_name();
        if ignore_residuais && is_ignored(&name, is_directory) {
            continue;
        }

        children.push(Child {
            path: child_path,
            name,
            is_directory,
        });
    }

    Ok(Frame {
        children,
        index: 0,
        depth,
    })
}

fn walk_directory(
    root: &Path,
    ignore_residuais: bool,
    entries: &mut Vec<(String, usize, bool)>,
) -> PyResult<()> {
    let mut stack = vec![read_frame(root, 1, ignore_residuais)?];

    while let Some(frame) = stack.last_mut() {
        if frame.index >= frame.children.len() {
            stack.pop();
            continue;
        }

        let child = frame.children[frame.index].clone();
        frame.index += 1;
        let depth = frame.depth;
        let name = child.name.to_string_lossy().into_owned();
        entries.push((name, depth, child.is_directory));

        if child.is_directory {
            let next_frame = read_frame(&child.path, depth + 1, ignore_residuais)?;
            stack.push(next_frame);
        }
    }

    Ok(())
}

fn is_ignored(name: &OsStr, is_directory: bool) -> bool {
    let name = name.to_string_lossy();
    if name.starts_with('.') {
        return true;
    }
    if name == "Thumbs.db" {
        return true;
    }
    if is_directory && (IGNORED_DIRECTORIES.contains(&name.as_ref()) || name.ends_with(".egg-info"))
    {
        return true;
    }
    !is_directory
        && IGNORED_FILE_SUFFIXES
            .iter()
            .any(|suffix| name.ends_with(suffix))
}

fn display_name(path: &Path) -> PyResult<String> {
    path.file_name()
        .map(|name| name.to_string_lossy().into_owned())
        .or_else(|| Some(path.to_string_lossy().into_owned()))
        .ok_or_else(|| PyValueError::new_err("path has no displayable name"))
}

fn python_io_error(path: &Path, error: io::Error) -> PyErr {
    let message = format!("{}: {}", path.display(), error);
    match error.kind() {
        io::ErrorKind::NotFound => PyFileNotFoundError::new_err(message),
        io::ErrorKind::PermissionDenied => PyPermissionError::new_err(message),
        _ => PyOSError::new_err(message),
    }
}

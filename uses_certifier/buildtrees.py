# uses-cert: stamp-file GOLD C0E0-E3DE-555C-8F4C
"""Recognition of build trees: folders that a build tool generated.

A folder is a build tree only when it holds an objective marker of
CMake or Ninja. The name of a folder, or a line of .gitignore, is never a
reason to skip it: ignoring a source would hide it from the check.
"""
from .constants import BUILD_TREE_FILES, BUILD_TREE_FOLDERS


# uses-cert: stamp GOLD 1B5F-AF35-9AF6-2AA8
def is_build_tree(folder):
    """True when the folder holds a CMake or Ninja marker."""
    return (any((folder / name).is_file() for name in BUILD_TREE_FILES)
            or any((folder / name).is_dir()
                   for name in BUILD_TREE_FOLDERS))
